"""The fixtures. The tests use a real bucket: a container that lives for one test run."""

import subprocess
import time
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from assets.bucket import Bucket, BucketDown
from assets.config import Settings
from assets.session import make_cookie
from assets.store import Store, migrate
from assets.web import create_app
from assets.worker import Worker
from tests import media

DEV = dict(
    line.split("=", 1)
    for line in (Path(__file__).parent.parent / "dev.env").read_text().splitlines()
    if line and not line.startswith("#")
)
NOW = 1_800_000_000


class Clock:
    now = NOW

    def __call__(self) -> float:
        return self.now


@pytest.fixture(scope="session")
def bucket_env():
    """The settings of a bucket that is empty and ready."""
    name = f"assets-test-{uuid4().hex[:8]}"
    env = {**DEV, "BUCKET_PORT": DEV["TEST_BUCKET_PORT"], "BUCKET_NAME": "assets-test"}
    try:
        subprocess.run(
            ["docker", "run", "--detach", "--name", name, "--memory", "512m"]
            + [
                "--publish",
                f"127.0.0.1:{env['BUCKET_PORT']}:9000",
                "--env",
                f"RUSTFS_ACCESS_KEY={env['BUCKET_KEY_ID']}",
            ]
            + ["--env", f"RUSTFS_SECRET_KEY={env['BUCKET_SECRET']}", "rustfs/rustfs:1.1.0"],
            check=True,
            capture_output=True,
        )
        settings = Settings.from_env(env)
        for _ in range(100):
            try:
                Bucket(settings).set_up(settings.origin)
                break
            except BucketDown:
                time.sleep(0.3)
        yield env
    finally:
        subprocess.run(["docker", "rm", "--force", name], capture_output=True)


@pytest.fixture
def settings(bucket_env, tmp_path) -> Settings:
    return Settings.from_env({**bucket_env, "DATA_DIR": str(tmp_path / "var")})


@pytest.fixture
def bucket(settings) -> Bucket:
    bucket = Bucket(settings)
    bucket.delete(*bucket.keys())
    return bucket


@pytest.fixture
def bucket_down(settings) -> Bucket:
    """A bucket at a port where nothing listens."""
    return Bucket(Settings.from_env({**DEV, "BUCKET_ENDPOINT": "http://127.0.0.1:1"}))


@pytest.fixture
def store(settings) -> Store:
    migrate(settings.database)
    return Store(settings.database)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def worker(store, bucket, clock) -> Worker:
    return Worker(store, bucket, clock)


class Member:
    """A member with a session, and the steps of the dashboard."""

    def __init__(self, app, name: str, settings: Settings) -> None:
        self.http = TestClient(app, cookies={"session": make_cookie(name, NOW + 3600, settings.session_secret)})

    def start(self, path: Path, upload_id: str | None = None, **change) -> httpx.Response:
        body = {"upload_id": upload_id or str(uuid4()), "name": path.name, "size": path.stat().st_size, **change}
        return self.http.post("/api/assets", json=body)

    def upload(self, path: Path, **change) -> str:
        """The three steps of an upload. Return the id of the asset."""
        started = self.start(path, **change).json()
        assert httpx.put(started["upload_url"], content=path.read_bytes()).status_code == 200
        asset_id = started["asset"]["id"]
        assert self.http.post(f"/api/assets/{asset_id}/uploaded").json()["status"] == "processing"
        return asset_id

    def assets(self) -> list[dict]:
        return self.http.get("/api/assets").json()["assets"]

    def asset(self, asset_id: str) -> dict:
        return next(a for a in self.assets() if a["id"] == asset_id)

    def link(self, asset_id: str, use: str = "view") -> httpx.Response:
        return self.http.get(f"/api/assets/{asset_id}/{use}")

    def delete(self, asset_id: str) -> httpx.Response:
        return self.http.delete(f"/api/assets/{asset_id}")


@pytest.fixture
def app(settings, store, bucket, clock):
    return create_app(settings, store, bucket, clock)


@pytest.fixture
def ana(app, settings) -> Member:
    return Member(app, "ana", settings)


@pytest.fixture
def ben(app, settings) -> Member:
    return Member(app, "ben", settings)


@pytest.fixture(scope="session")
def files(tmp_path_factory) -> dict[str, Path]:
    return media.make_all(tmp_path_factory.mktemp("media"))


def error(response: httpx.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def wait_for(done, seconds: float = 30) -> None:
    end = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < end, "too slow"
        time.sleep(0.1)

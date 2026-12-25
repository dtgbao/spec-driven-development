"""The two processes, as start.sh starts them."""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from assets.session import make_cookie
from tests.conftest import wait_for

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def env(bucket_env, bucket, tmp_path) -> dict[str, str]:
    return {**os.environ, **bucket_env, "DATA_DIR": str(tmp_path / "new" / "var")}


@pytest.fixture
def running(env):
    """The app from an empty folder. Yields a client with a session."""

    def start(module: str) -> subprocess.Popen:
        return subprocess.Popen([sys.executable, "-m", module], cwd=ROOT, env=env)

    assert start("assets.setup").wait(30) == 0
    processes = [start("assets.web"), start("assets.worker")]
    cookie = make_cookie("ana", int(time.time()) + 3600, env["SESSION_SECRET"].encode())
    with httpx.Client(base_url=f"http://127.0.0.1:{env['APP_PORT']}", cookies={"session": cookie}) as http:
        try:
            wait_for(lambda: answers(http))
            yield http
        finally:
            for p in processes:
                p.terminate()
            web, worker = (p.wait(15) for p in processes)
            assert web in (0, -signal.SIGTERM) and worker == 0


def answers(http: httpx.Client) -> bool:
    try:
        return http.get("/api/assets").status_code == 200
    except httpx.TransportError:
        return False


def upload(http: httpx.Client, path: Path) -> str:
    body = {"upload_id": str(uuid4()), "name": path.name, "size": path.stat().st_size}
    started = http.post("/api/assets", json=body).json()
    httpx.put(started["upload_url"], content=path.read_bytes(), timeout=30).raise_for_status()
    return http.post(f"/api/assets/{started['asset']['id']}/uploaded").json()["id"]


def test_the_other_requests_stay_fast_during_two_videos(running, files):
    def status() -> dict[str, str]:
        return {a["id"]: a["status"] for a in running.get("/api/assets").json()["assets"]}

    images = [upload(running, files["png"]) for _ in range(5)]
    wait_for(lambda: set(status().values()) == {"ready"})
    videos = [upload(running, files["long"]) for _ in range(2)]
    time.sleep(0.7)
    slowest: dict[str, float] = {}
    for image in images:
        for method, path in (
            ("GET", ""),
            ("GET", f"/{image}/view"),
            ("GET", f"/{image}/download"),
            ("DELETE", f"/{image}"),
        ):
            started = time.monotonic()
            running.request(method, f"/api/assets{path}").raise_for_status()
            slowest[method + path[-9:]] = time.monotonic() - started
    assert [status()[v] for v in videos] == ["processing"] * 2  # the videos were in process all the time
    assert max(slowest.values()) < 0.3, slowest


def test_a_second_worker_does_not_start(running, env):
    second = subprocess.run([sys.executable, "-m", "assets.worker"], cwd=ROOT, env=env, capture_output=True, text=True)
    assert (second.returncode, second.stderr) == (1, "Another worker runs.\n")

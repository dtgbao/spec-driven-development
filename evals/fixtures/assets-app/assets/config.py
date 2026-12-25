"""The settings. Each one comes from the environment."""

import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    port: int
    origin: str  # the address of the dashboard. The bucket accepts uploads only from it
    data: Path
    session_secret: bytes
    sign_in_url: str
    dev_members: tuple[str, ...]  # empty in production: then /dev/sign-in does not exist
    bucket_endpoint: str | None  # None: Amazon S3
    bucket_name: str
    bucket_key_id: str
    bucket_secret: str

    @property
    def database(self) -> Path:
        return self.data / "assets.db"

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "Settings":
        missing = [k for k in ("SESSION_SECRET", "BUCKET_NAME", "BUCKET_KEY_ID", "BUCKET_SECRET") if not env.get(k)]
        if missing:
            sys.exit(f"Not set: {', '.join(missing)}. See dev.env.")
        port = int(env.get("APP_PORT", "8000"))
        local = f"http://127.0.0.1:{env['BUCKET_PORT']}" if env.get("BUCKET_PORT") else None
        members = tuple(m for m in env.get("DEV_MEMBERS", "").split(",") if m)
        return cls(
            port=port,
            origin=env.get("APP_ORIGIN", f"http://127.0.0.1:{port}"),
            data=Path(env.get("DATA_DIR", "var")),
            session_secret=env["SESSION_SECRET"].encode(),
            sign_in_url=env.get("SIGN_IN_URL", "/dev/sign-in" if members else "/"),
            dev_members=members,
            bucket_endpoint=env.get("BUCKET_ENDPOINT", local),
            bucket_name=env["BUCKET_NAME"],
            bucket_key_id=env["BUCKET_KEY_ID"],
            bucket_secret=env["BUCKET_SECRET"],
        )

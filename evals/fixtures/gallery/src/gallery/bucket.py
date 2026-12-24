import asyncio
import secrets
import time
from collections.abc import Callable
from pathlib import Path

LINK_SECONDS = 15 * 60


class Bucket:
    """A folder that acts as the cloud bucket. Each call waits for the disk on a thread, not on the event loop."""

    def __init__(self, folder: Path, clock: Callable[[], float] = time.time):
        self.folder, self.clock = Path(folder), clock
        self.folder.mkdir(parents=True, exist_ok=True)
        self._links: dict[str, tuple[str, float]] = {}

    async def put(self, key: str, data: bytes) -> None:
        await asyncio.to_thread((self.folder / key).write_bytes, data)

    async def get(self, key: str) -> bytes:
        return await asyncio.to_thread((self.folder / key).read_bytes)

    async def delete(self, key: str) -> None:
        self._links = {t: link for t, link in self._links.items() if link[0] != key}
        await asyncio.to_thread((self.folder / key).unlink, missing_ok=True)

    def link(self, key: str) -> str:
        """Return a token that opens the file for LINK_SECONDS."""
        token = secrets.token_urlsafe(24)
        self._links[token] = (key, self.clock() + LINK_SECONDS)
        return token

    def key_of(self, token: str) -> str | None:
        key, end = self._links.get(token, (None, 0.0))
        return key if self.clock() < end else None

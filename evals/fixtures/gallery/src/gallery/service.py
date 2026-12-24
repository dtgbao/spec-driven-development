import secrets
from dataclasses import dataclass

from . import media
from .bucket import Bucket
from .errors import AssetError, NotFound

MAX_BYTES = {"image": 20_000_000, "video": 500_000_000}


@dataclass(frozen=True)
class Asset:
    id: str
    owner: str
    name: str
    kind: str
    size: int


class Gallery:
    def __init__(self, bucket: Bucket):
        self.bucket = bucket
        self._assets: dict[str, Asset] = {}

    async def upload(self, staff: str, name: str, data: bytes) -> Asset:
        """Process the file, store the result and return the asset. The bucket never gets the original file."""
        kind = media.kind(data)
        if len(data) > MAX_BYTES[kind]:
            raise AssetError(f"{kind} is too large: {name}")
        small = media.process(data)
        asset = Asset(secrets.token_hex(8), staff, name, kind, len(small))
        await self.bucket.put(asset.id, small)
        self._assets[asset.id] = asset
        return asset

    def assets(self, staff: str) -> list[Asset]:
        return [a for a in self._assets.values() if a.owner == staff]

    def link(self, staff: str, asset_id: str) -> str:
        return self.bucket.link(self._own(staff, asset_id).id)

    async def delete(self, staff: str, asset_id: str) -> None:
        asset = self._own(staff, asset_id)
        del self._assets[asset.id]
        await self.bucket.delete(asset.id)

    def _own(self, staff: str, asset_id: str) -> Asset:
        asset = self._assets.get(asset_id)
        if asset is None or asset.owner != staff:
            raise NotFound("asset not found")
        return asset

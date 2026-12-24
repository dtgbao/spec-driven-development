import struct
import tempfile
import unittest
from pathlib import Path

from gallery import AssetError, Gallery, NotFound
from gallery.bucket import LINK_SECONDS, Bucket

IMAGE = b"RIMG" + struct.pack(">HH", 2, 2) + bytes([4] * 4)
SMALL = b"RIMG" + struct.pack(">HH", 1, 1) + bytes([4])


class GalleryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder, self.now = Path(tmp.name), 1000.0
        self.gallery = Gallery(Bucket(self.folder, clock=lambda: self.now))

    async def test_upload_stores_only_the_processed_file(self):
        asset = await self.gallery.upload("ana", "dish.rimg", IMAGE)
        self.assertEqual((asset.owner, asset.kind, asset.size), ("ana", "image", len(SMALL)))
        self.assertEqual([p.read_bytes() for p in self.folder.iterdir()], [SMALL])

    async def test_a_refused_file_leaves_nothing(self):
        with self.assertRaises(AssetError):
            await self.gallery.upload("ana", "menu.pdf", b"%PDF-1.7 and more")
        self.assertEqual((self.gallery.assets("ana"), list(self.folder.iterdir())), ([], []))

    async def test_only_the_owner_gets_the_asset(self):
        asset = await self.gallery.upload("ana", "dish.rimg", IMAGE)
        self.assertEqual(self.gallery.assets("ben"), [])
        with self.assertRaisesRegex(NotFound, "asset not found"):
            self.gallery.link("ben", asset.id)
        with self.assertRaisesRegex(NotFound, "asset not found"):
            await self.gallery.delete("ben", asset.id)

    async def test_a_link_expires(self):
        asset = await self.gallery.upload("ana", "dish.rimg", IMAGE)
        token = self.gallery.link("ana", asset.id)
        self.now += LINK_SECONDS - 1
        self.assertEqual(self.gallery.bucket.key_of(token), asset.id)
        self.now += 1
        self.assertIsNone(self.gallery.bucket.key_of(token))

    async def test_delete_removes_the_file_and_its_links(self):
        asset = await self.gallery.upload("ana", "dish.rimg", IMAGE)
        token = self.gallery.link("ana", asset.id)
        await self.gallery.delete("ana", asset.id)
        self.assertEqual((self.gallery.assets("ana"), list(self.folder.iterdir())), ([], []))
        self.assertIsNone(self.gallery.bucket.key_of(token))

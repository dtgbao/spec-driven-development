import asyncio
import json
import struct
import tempfile
import unittest
from pathlib import Path

from gallery import Gallery
from gallery.bucket import Bucket
from gallery.server import Server

IMAGE = b"RIMG" + struct.pack(">HH", 2, 2) + bytes([4] * 4)


class ServerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        server = await Server(Gallery(Bucket(Path(tmp.name)))).start()
        self.addCleanup(server.close)
        self.port = server.sockets[0].getsockname()[1]

    async def send(self, method: str, path: str, staff: str = "ana", body: bytes = b"") -> tuple[int, bytes]:
        reader, writer = await asyncio.open_connection("127.0.0.1", self.port)
        writer.write(f"{method} {path} HTTP/1.1\r\nX-Staff: {staff}\r\nContent-Length: {len(body)}\r\n\r\n".encode() + body)
        head, _, data = (await reader.read()).partition(b"\r\n\r\n")
        writer.close()
        return int(head.split()[1]), data

    async def test_upload_view_and_delete(self):
        status, body = await self.send("POST", "/assets?name=dish.rimg", body=IMAGE)
        asset = json.loads(body)
        self.assertEqual((status, asset["name"]), (201, "dish.rimg"))
        self.assertIn(b"dish.rimg", (await self.send("GET", "/"))[1])
        url = json.loads((await self.send("GET", f"/assets/{asset['id']}/link"))[1])["url"]
        self.assertEqual((await self.send("GET", url))[1][:4], b"RIMG")
        self.assertEqual((await self.send("DELETE", f"/assets/{asset['id']}"))[0], 204)
        self.assertEqual((await self.send("GET", url))[0], 404)

    async def test_refusals(self):
        self.assertEqual((await self.send("GET", "/", staff=""))[0], 401)
        self.assertEqual(await self.send("POST", "/assets", body=b"%PDF"), (400, b"not an image or a video"))
        self.assertEqual(await self.send("GET", "/assets/none/link"), (404, b"asset not found"))

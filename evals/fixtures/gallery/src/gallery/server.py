import asyncio
import html
import json
import sys
from dataclasses import asdict
from http import HTTPStatus
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .bucket import Bucket
from .errors import AssetError, NotFound
from .service import Gallery

PAGE = """<!doctype html><title>Assets</title><h1>Assets of {staff}</h1>
<input type="file" id="file"><ul>{rows}</ul>
<script>
file.onchange = async () => {{
  await fetch("/assets?name=" + encodeURIComponent(file.files[0].name), {{method: "POST", body: file.files[0]}});
  location.reload();
}};
</script>"""


class Server:
    def __init__(self, gallery: Gallery):
        self.gallery = gallery

    async def start(self, port: int = 0) -> asyncio.Server:
        return await asyncio.start_server(self._client, "127.0.0.1", port)

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """Answer one request and close the connection."""
        try:
            method, target, _ = (await reader.readline()).decode("latin-1").split(" ", 2)
            headers = {}
            while line := (await reader.readline()).decode("latin-1").strip():
                name, _, value = line.partition(":")
                headers[name.lower()] = value.strip()
            body = await reader.readexactly(int(headers.get("content-length", 0)))
            status, kind, data = await self._answer(method, target, headers.get("x-staff", ""), body)
            head = f"HTTP/1.1 {status} {HTTPStatus(status).phrase}\r\nContent-Type: {kind}\r\n"
            writer.write(f"{head}Content-Length: {len(data)}\r\nConnection: close\r\n\r\n".encode() + data)
            await writer.drain()
        except (ValueError, asyncio.IncompleteReadError, ConnectionError):
            pass  # not a full HTTP request
        finally:
            writer.close()

    async def _answer(self, method: str, target: str, staff: str, body: bytes) -> tuple[int, str, bytes]:
        url = urlsplit(target)
        parts = url.path.strip("/").split("/")
        if method == "GET" and parts[0] == "files" and len(parts) == 2:
            key = self.gallery.bucket.key_of(parts[1])
            if key is None:
                return 404, "text/plain", b"link not found"
            return 200, "application/octet-stream", await self.gallery.bucket.get(key)
        if not staff:
            return 401, "text/plain", b"sign in"
        try:
            match method, parts:
                case "GET", [""]:
                    rows = "".join(f"<li>{html.escape(a.name)}</li>" for a in self.gallery.assets(staff))
                    return 200, "text/html", PAGE.format(staff=html.escape(staff), rows=rows).encode()
                case "GET", ["assets"]:
                    return self._json(200, [asdict(a) for a in self.gallery.assets(staff)])
                case "POST", ["assets"]:
                    name = parse_qs(url.query).get("name", ["file"])[0]
                    return self._json(201, asdict(await self.gallery.upload(staff, name, body)))
                case "GET", ["assets", asset_id, "link"]:
                    return self._json(200, {"url": f"/files/{self.gallery.link(staff, asset_id)}"})
                case "DELETE", ["assets", asset_id]:
                    await self.gallery.delete(staff, asset_id)
                    return 204, "text/plain", b""
        except NotFound as e:
            return 404, "text/plain", str(e).encode()
        except AssetError as e:
            return 400, "text/plain", str(e).encode()
        return 404, "text/plain", b"no such page"

    @staticmethod
    def _json(status: int, value: object) -> tuple[int, str, bytes]:
        return status, "application/json", json.dumps(value).encode()


async def main(port: int) -> None:
    server = await Server(Gallery(Bucket(Path("bucket")))).start(port)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if sys.argv[1:] else 8080))

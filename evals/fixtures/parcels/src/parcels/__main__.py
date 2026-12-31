from http.server import BaseHTTPRequestHandler, HTTPServer

from . import config, store
from .app import handle


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        length = int(self.headers.get("Content-Length") or 0)
        status, kind, body = handle(
            self.server.db, self.command, self.path, self.headers.get("X-Session"), self.rfile.read(length)
        )
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body)

    do_PUT = do_GET


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", config.PORT), Handler)
    server.db = store.connect(config.DATABASE)
    server.serve_forever()

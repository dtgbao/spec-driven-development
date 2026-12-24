"""The web page of the desk. PORT is the port; the default is 8765."""
import os
from datetime import date
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from . import store
from .loans import DeskError, Library

PAGE = """<!doctype html><html lang="en"><title>Desk</title><h1>Loan desk</h1>{alert}
<h2>Check out</h2><form method="post" action="/checkout"><label>Member <input name="member" required></label>
<label>Book <select name="isbn">{books}</select></label> <button>Check out</button></form>
<h2>Active loans</h2><table><tr><th>Loan<th>Book<th>Member<th>Due<th></tr>{loans}</table></html>"""


def page(library: Library, message: str = "") -> str:
    books = "".join(f'<option value="{escape(i)}">{escape(t)}</option>' for i, t in library.books.items())
    loans = "".join(f'<tr><td>{l.id}<td>{escape(library.books[l.isbn])}<td>{escape(l.member)}<td>{l.due}<td><form method="post" action="/return">'
                    f'<button name="loan" value="{l.id}">Return loan {l.id}</button></form></tr>' for l in library.loans if l.returned is None)
    return PAGE.format(alert=f'<p role="alert">{escape(message)}</p>' if message else "", books=books, loans=loans)


class Desk(BaseHTTPRequestHandler):
    def answer(self, body: str, status: int = 200) -> None:
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        self.answer(page(store.load())) if self.path == "/" else self.answer("not found", 404)

    def do_POST(self) -> None:
        form = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()).items()}
        library = store.load()
        try:
            if self.path == "/checkout":
                loan = library.checkout(form.get("member", ""), form.get("isbn", ""), date.today())
                message = f"Loan {loan.id} is due on {loan.due}"
            else:
                loan = library.return_book(int(form.get("loan", 0)), date.today())
                message = f"Loan {loan.id} returned. Fee: {loan.fee:.2f}"
        except DeskError as e:
            return self.answer(page(library, str(e)), 409)
        store.save(library)
        self.answer(page(library, message))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    print(f"Loan desk on http://localhost:{port}", flush=True)
    HTTPServer(("127.0.0.1", port), Desk).serve_forever()

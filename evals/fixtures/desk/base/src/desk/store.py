"""Keep the library in one JSON file. DESK_DATA names it. The default is desk-data.json in the current folder."""
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path

from .loans import Library, Loan


def path() -> Path:
    return Path(os.environ.get("DESK_DATA", "desk-data.json"))


def load() -> Library:
    if not path().exists():
        return Library()
    data = json.loads(path().read_text(encoding="utf-8"))
    return Library(data["books"], [read(l) for l in data["loans"]])


def read(row: dict) -> Loan:
    returned = date.fromisoformat(row["returned"]) if row["returned"] else None
    return Loan(row["id"], row["member"], row["isbn"], date.fromisoformat(row["start"]), date.fromisoformat(row["due"]), returned, Decimal(row["fee"]))


def save(library: Library) -> None:
    loans = [{"id": l.id, "member": l.member, "isbn": l.isbn, "start": l.start.isoformat(), "due": l.due.isoformat(),
              "returned": l.returned.isoformat() if l.returned else None, "fee": str(l.fee)} for l in library.loans]
    path().write_text(json.dumps({"books": library.books, "loans": loans}, indent=1) + "\n", encoding="utf-8")

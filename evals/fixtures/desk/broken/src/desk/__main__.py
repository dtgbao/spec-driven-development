"""The command line of the desk."""
import argparse
import sys
from datetime import date
from decimal import Decimal

from . import store
from .loans import DeskError, Library, Loan
from .receipts import print_receipt


def line(library: Library, loan: Loan) -> str:
    return f"loan {loan.id}: {library.books[loan.isbn]} ({loan.isbn}) to {loan.member}, due {loan.due}"


def books(library: Library, a) -> None:
    on_loan = {l.isbn for l in library.loans if l.returned is None}
    for isbn, title in library.books.items():
        print(f"{isbn}  {title}{'  (on loan)' if isbn in on_loan else ''}")


def checkout(library: Library, a) -> None:
    loan = library.checkout(a.member, a.isbn, a.on)
    print(line(library, loan))
    print_receipt(library, loan)


def return_book(library: Library, a) -> None:
    loan = library.return_book(a.loan, a.on)
    print(f"loan {loan.id} returned, fee {loan.fee:.2f}")


def loans(library: Library, a) -> None:
    active = [l for l in library.loans if l.returned is None]
    print("\n".join(line(library, l) for l in active) or "no active loans")


def report(library: Library, a) -> None:
    today = [l for l in library.loans if l.returned == a.on]
    print(f"{a.on}: {len(today)} returned, fees {sum((l.fee for l in today), Decimal(0)):.2f}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="desk", description="The loan desk of a library branch.")
    sub = p.add_subparsers(dest="command", required=True)
    dated = argparse.ArgumentParser(add_help=False)
    dated.add_argument("--on", type=date.fromisoformat, default=date.today(), metavar="YYYY-MM-DD", help="the day; default: today")
    sub.add_parser("books", help="list the books").set_defaults(run=books)
    c = sub.add_parser("checkout", parents=[dated], help="lend a book to a member")
    c.add_argument("member")
    c.add_argument("isbn")
    c.set_defaults(run=checkout)
    c = sub.add_parser("return", parents=[dated], help="take a book back")
    c.add_argument("loan", type=int)
    c.set_defaults(run=return_book)
    sub.add_parser("loans", help="list the active loans").set_defaults(run=loans)
    sub.add_parser("report", parents=[dated], help="the returns and the fees of one day").set_defaults(run=report)
    a = p.parse_args(argv)
    library = store.load()
    try:
        a.run(library, a)
    except DeskError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    store.save(library)
    return 0


if __name__ == "__main__":
    sys.exit(main())

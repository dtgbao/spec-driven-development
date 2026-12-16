from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from itertools import count

from .catalog import Catalog

LOAN_DAYS = 14
MAX_LOANS = 3
DAILY_FEE = Decimal("0.25")


class LoanError(Exception):
    pass


@dataclass
class Loan:
    id: int
    member_id: str
    isbn: str
    start: date
    due: date
    returned: date | None = None
    fee: Decimal = Decimal("0.00")


def late_fee(due: date, returned: date) -> Decimal:
    days_late = (returned - due).days
    if days_late < 0:
        return Decimal("0.00")
    return (DAILY_FEE * max(days_late, 1)).quantize(Decimal("0.01"))


class Library:
    def __init__(self, catalog: Catalog) -> None:
        self.catalog = catalog
        self._loans: dict[int, Loan] = {}
        self._ids = count(1)

    def loans(self) -> list[Loan]:
        return list(self._loans.values())

    def checkout(self, member_id: str, isbn: str, today: date) -> Loan:
        if self.catalog.find(isbn) is None:
            raise LoanError(f"unknown isbn: {isbn}")
        if any(l.isbn == isbn and l.returned is None for l in self._loans.values()):
            raise LoanError(f"book is on loan: {isbn}")
        active = [l for l in self._loans.values() if l.member_id == member_id and l.returned is None]
        if len(active) >= MAX_LOANS:
            raise LoanError(f"loan limit reached: {member_id}")
        loan = Loan(next(self._ids), member_id, isbn, today, today + timedelta(days=LOAN_DAYS))
        self._loans[loan.id] = loan
        return loan

    def return_book(self, loan_id: int, today: date) -> Decimal:
        loan = self._loans.get(loan_id)
        if loan is None:
            raise LoanError(f"unknown loan: {loan_id}")
        if loan.returned is not None:
            raise LoanError(f"loan already returned: {loan_id}")
        loan.returned = today
        loan.fee = late_fee(loan.due, today)
        return loan.fee

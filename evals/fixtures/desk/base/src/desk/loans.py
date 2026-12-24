"""The lending rules of the branch. Callers pass the date."""
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

LOAN_DAYS = 14
MAX_LOANS = 3
DAILY_FEE = Decimal("0.25")


class DeskError(Exception):
    """The desk shows this message to the staff."""


@dataclass
class Loan:
    id: int
    member: str
    isbn: str
    start: date
    due: date
    returned: date | None = None
    fee: Decimal = Decimal("0.00")


@dataclass
class Library:
    books: dict[str, str] = field(default_factory=dict)  # isbn -> title
    loans: list[Loan] = field(default_factory=list)

    def loan(self, loan_id: int) -> Loan:
        found = next((l for l in self.loans if l.id == loan_id), None)
        if found is None:
            raise DeskError(f"unknown loan: {loan_id}")
        if found.returned is not None:
            raise DeskError(f"loan already returned: {loan_id}")
        return found

    def checkout(self, member: str, isbn: str, today: date) -> Loan:
        if isbn not in self.books:
            raise DeskError(f"unknown book: {isbn}")
        active = [l for l in self.loans if l.returned is None]
        if any(l.isbn == isbn for l in active):
            raise DeskError(f"book is on loan: {isbn}")
        if sum(l.member == member for l in active) >= MAX_LOANS:
            raise DeskError(f"loan limit reached: {member}")
        loan = Loan(len(self.loans) + 1, member, isbn, today, today + timedelta(days=LOAN_DAYS))
        self.loans.append(loan)
        return loan

    def return_book(self, loan_id: int, today: date) -> Loan:
        loan = self.loan(loan_id)
        loan.returned = today
        loan.fee = DAILY_FEE * max((today - loan.due).days, 0)
        return loan

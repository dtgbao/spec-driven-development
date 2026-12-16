"""End-of-day figures for the branch desk."""
from datetime import date
from decimal import Decimal

from .loans import Library


def fees_on(library: Library, day: date) -> Decimal:
    """Sum of the fees of the loans that were returned on one day."""
    return sum((l.fee for l in library.loans() if l.returned == day), Decimal("0.00"))


def on_loan(library: Library) -> int:
    return sum(1 for l in library.loans() if l.returned is None)

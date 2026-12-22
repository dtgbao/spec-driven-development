from dataclasses import dataclass, field
from decimal import Decimal

from .errors import ReportError


@dataclass
class Expense:
    id: str
    title: str
    amount: Decimal
    receipt_key: str | None = None


@dataclass
class Report:
    id: str
    employee: str
    expenses: dict[str, Expense] = field(default_factory=dict)
    submitted: bool = False

    def add(self, expense: Expense) -> None:
        if self.submitted:
            raise ReportError(f"report is submitted: {self.id}")
        if expense.id in self.expenses:
            raise ReportError(f"duplicate expense: {expense.id}")
        self.expenses[expense.id] = expense

    def attach_receipt(self, expense_id: str, key: str) -> None:
        """key names the stored file. This class does not read the file."""
        if self.submitted:
            raise ReportError(f"report is submitted: {self.id}")
        if expense_id not in self.expenses:
            raise ReportError(f"unknown expense: {expense_id}")
        self.expenses[expense_id].receipt_key = key

    def submit(self) -> None:
        missing = [e.id for e in self.expenses.values() if e.receipt_key is None]
        if missing:
            raise ReportError(f"no receipt: {', '.join(missing)}")
        self.submitted = True

    def total(self) -> Decimal:
        return sum((e.amount for e in self.expenses.values()), Decimal("0.00"))

from dataclasses import dataclass
from datetime import datetime

from app.orders.domain.exceptions import OrderAlreadyPaidError


@dataclass
class Order:
    id: int | None
    email: str
    cents: int
    status: str = "new"
    payment_id: str | None = None
    paid_at: datetime | None = None

    def check_payable(self) -> None:
        if self.status != "new":
            raise OrderAlreadyPaidError()

    def pay(self, payment_id: str, now: datetime) -> None:
        self.check_payable()
        self.status, self.payment_id, self.paid_at = "paid", payment_id, now

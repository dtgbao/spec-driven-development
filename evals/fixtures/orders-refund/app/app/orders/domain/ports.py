from typing import Any, Protocol

from app.orders.domain.order import Order


class OrderRepository(Protocol):
    async def get(self, order_id: int) -> Order | None: ...
    async def save(self, order: Order) -> Order: ...


class PaymentGateway(Protocol):
    async def charge(self, key: str, token: str, cents: int) -> str: ...


class JobQueue(Protocol):
    async def add(self, kind: str, payload: dict[str, Any]) -> None: ...


class Mailer(Protocol):
    async def send(self, to: str, subject: str, body: str) -> None: ...

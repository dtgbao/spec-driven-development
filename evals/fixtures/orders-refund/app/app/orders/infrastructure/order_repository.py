from dataclasses import asdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.orders.domain.order import Order
from app.orders.infrastructure.models import OrderModel

FIELDS = ("id", "email", "cents", "status", "payment_id", "paid_at")


def to_entity(model: OrderModel) -> Order:
    return Order(**{f: getattr(model, f) for f in FIELDS})


class SqlAlchemyOrderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, order_id: int) -> Order | None:
        model = await self.session.get(OrderModel, order_id)
        return to_entity(model) if model else None

    async def save(self, order: Order) -> Order:
        model = await self.session.merge(OrderModel(**asdict(order)))
        await self.session.flush()  # a new order gets its ID, with no commit
        return to_entity(model)

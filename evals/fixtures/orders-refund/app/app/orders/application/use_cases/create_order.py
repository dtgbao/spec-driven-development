from app.orders.domain.order import Order
from app.orders.domain.ports import OrderRepository


class CreateOrderUseCase:
    def __init__(self, orders: OrderRepository):
        self.orders = orders

    async def execute(self, email: str, cents: int) -> Order:
        return await self.orders.save(Order(id=None, email=email, cents=cents))

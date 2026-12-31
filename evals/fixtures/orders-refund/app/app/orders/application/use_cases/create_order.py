from app.orders.domain.order import Order
from app.orders.domain.ports import OrderRepository
from app.shared.unit_of_work import UnitOfWork


class CreateOrderUseCase:
    def __init__(self, orders: OrderRepository, uow: UnitOfWork):
        self.orders, self.uow = orders, uow

    async def execute(self, email: str, cents: int) -> Order:
        order = await self.orders.save(Order(id=None, email=email, cents=cents))
        await self.uow.commit()
        return order

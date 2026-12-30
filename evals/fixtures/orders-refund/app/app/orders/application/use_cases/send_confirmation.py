from app.orders.domain.exceptions import OrderNotFoundError
from app.orders.domain.ports import Mailer, OrderRepository


class SendConfirmationUseCase:
    def __init__(self, orders: OrderRepository, mailer: Mailer):
        self.orders, self.mailer = orders, mailer

    async def execute(self, order_id: int) -> None:
        order = await self.orders.get(order_id)
        if order is None:
            raise OrderNotFoundError()
        body = f"We received {order.cents / 100:.2f} EUR for your order {order.id}."
        await self.mailer.send(order.email, "Your order", body)

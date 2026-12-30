from datetime import UTC, datetime

from app.orders.domain.exceptions import OrderNotFoundError
from app.orders.domain.order import Order
from app.orders.domain.ports import JobQueue, OrderRepository, PaymentGateway


class PayOrderUseCase:
    def __init__(self, orders: OrderRepository, payments: PaymentGateway, jobs: JobQueue):
        self.orders, self.payments, self.jobs = orders, payments, jobs

    async def execute(self, order_id: int, token: str) -> Order:
        order = await self.orders.get(order_id)
        if order is None:
            raise OrderNotFoundError()
        order.check_payable()
        payment_id = await self.payments.charge(f"order-{order_id}", token, order.cents)
        order.pay(payment_id, datetime.now(UTC))
        await self.jobs.add("send_confirmation", {"order_id": order_id})
        return await self.orders.save(order)  # the last step: it also commits the job

from datetime import UTC, datetime

from app.orders.domain.exceptions import OrderNotFoundError
from app.orders.domain.order import Order
from app.orders.domain.ports import JobQueue, OrderRepository, PaymentGateway
from app.shared.unit_of_work import UnitOfWork


class PayOrderUseCase:
    def __init__(self, orders: OrderRepository, payments: PaymentGateway, jobs: JobQueue, uow: UnitOfWork):
        self.orders, self.payments, self.jobs, self.uow = orders, payments, jobs, uow

    async def execute(self, order_id: int, token: str) -> Order:
        order = await self.orders.get(order_id)
        if order is None:
            raise OrderNotFoundError()
        order.check_payable()
        payment_id = await self.payments.charge(f"order-{order_id}", token, order.cents)
        order.pay(payment_id, datetime.now(UTC))
        await self.jobs.add("send_confirmation", {"order_id": order_id})
        order = await self.orders.save(order)
        await self.uow.commit()  # the last step: the order and the job
        return order

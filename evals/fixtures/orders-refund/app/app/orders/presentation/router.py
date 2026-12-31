from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends

from app.db import SessionDep
from app.orders.application.use_cases.create_order import CreateOrderUseCase
from app.orders.application.use_cases.pay_order import PayOrderUseCase
from app.orders.domain.exceptions import OrderNotFoundError
from app.orders.infrastructure.http_payment_gateway import HttpPaymentGateway
from app.orders.infrastructure.job_queue import SqlJobQueue
from app.orders.infrastructure.order_repository import SqlAlchemyOrderRepository
from app.orders.presentation.schemas import NewOrder, OrderResponse, Payment

router = APIRouter(prefix="/orders", tags=["orders"])


@lru_cache
def get_payments() -> HttpPaymentGateway:
    return HttpPaymentGateway()


PaymentsDep = Annotated[HttpPaymentGateway, Depends(get_payments)]


@router.post("", status_code=201)
async def create(body: NewOrder, session: SessionDep) -> OrderResponse:
    order = await CreateOrderUseCase(SqlAlchemyOrderRepository(session), session).execute(body.email, body.cents)
    return OrderResponse.model_validate(order)


@router.post("/{order_id}/pay")
async def pay(order_id: int, body: Payment, session: SessionDep, payments: PaymentsDep) -> OrderResponse:
    use_case = PayOrderUseCase(SqlAlchemyOrderRepository(session), payments, SqlJobQueue(session), session)
    return OrderResponse.model_validate(await use_case.execute(order_id, body.token))


@router.get("/{order_id}")
async def get(order_id: int, session: SessionDep) -> OrderResponse:
    order = await SqlAlchemyOrderRepository(session).get(order_id)
    if order is None:
        raise OrderNotFoundError()
    return OrderResponse.model_validate(order)

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.orders.domain.exceptions import OrderAlreadyPaidError, PaymentDeclinedError, PaymentUnavailableError


async def already_paid_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": "Order already paid"})


async def declined_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=402, content={"detail": str(exc)})


async def unavailable_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "The payment provider does not answer"})


def add_order_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(OrderAlreadyPaidError, already_paid_handler)
    app.add_exception_handler(PaymentDeclinedError, declined_handler)
    app.add_exception_handler(PaymentUnavailableError, unavailable_handler)

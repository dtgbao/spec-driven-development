# Event-driven

This is an addition. Use it on top of Layered, DDD + Hexagonal or Vertical slice, and only if a requirement needs it.

## When to use

- One action must start work in other modules, such as a refund, an email or a stock update.
- The other work can finish later (eventual consistency).
- Do not use it when the caller needs all results immediately.

## Flow

```text
REQUEST (one transaction)
HTTP -> router -> cancel_order (rules) -> orders table
                         |
                         +-> OrderCancelled -> outbox_events table

WORKER (one transaction for each event)
outbox_events table -> dispatch_next -> billing.refund_order -> refunds table
```

`orders` does not know that `billing` exists.

The outbox is like an outgoing mail tray. The request puts the letter in the tray, and the worker sends it later. The order and the event are saved together, so an event is never lost.

Do not call the handlers directly in the request. With a request-scoped commit, they would run **before** the commit. With a commit in the service, a crash after the commit would lose the event.

## Folder hierarchy

```text
app/
├── billing/
│   ├── handlers.py            # refund_order
│   └── models.py              # refunds table
├── orders/
│   ├── events.py              # OrderCancelled
│   ├── exception_handlers.py  # errors of orders -> HTTP errors
│   ├── exceptions.py          # business errors
│   ├── models.py              # orders table
│   ├── router.py              # HTTP
│   ├── schemas.py             # DTO: request and response
│   └── service.py             # rules, adds the event
├── shared/
│   ├── exception_handlers.py  # common errors -> HTTP errors
│   ├── exceptions.py          # common errors, such as not found
│   └── outbox.py              # outbox_events table, subscribe, dispatch
├── db.py                      # shared setup
├── main.py                    # starts the API
└── worker.py                  # sends the events
```

**Also add, if the app needs them:** `migrations/` and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `<domain>/events.py` | Plain data with the IDs | Nothing |
| `<domain>/schemas.py` | The DTOs. An event is a dataclass, not a DTO | Pydantic only |
| `<domain>/handlers.py` | The reactions | `events.py` of another module, and nothing else of it |

## Good and Bad

- **Good:** you add a new reaction without a change to `orders`.
- **Bad:** the flow is harder to follow and debug.

## Caution

- An event that always fails stops the events after it. For production, count the tries, then set the status to `failed`.
- If a handler calls an external API, such as a payment service, the call can occur two times. Send an idempotency key.
- When other services need the events, let the worker send them to a message broker.
- SQLite ignores `skip_locked`. Use PostgreSQL for more than one worker.

## Code

Start the API and the worker as two processes: `fastapi run app/main.py` and `python -m app.worker`. `app/db.py` is in `overview.md`.

### `app/shared/exceptions.py`

```python
class NotFoundError(Exception):  # a common error: plain Python, no HTTP
    def __init__(self, name: str):
        super().__init__(f"{name} not found")
```

### `app/shared/exception_handlers.py`

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.shared.exceptions import NotFoundError


async def not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


def add_shared_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(NotFoundError, not_found_handler)  # also for each subclass
```

### `app/shared/outbox.py`

```python
from collections import defaultdict
from collections.abc import Callable
from dataclasses import asdict

from sqlalchemy import JSON, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, SessionLocal

_handlers: dict[str, list[tuple[type, Callable]]] = defaultdict(list)


class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="pending")


def subscribe(event_class: type, handler: Callable) -> None:
    _handlers[event_class.__name__].append((event_class, handler))


def add_event(session: AsyncSession, event) -> None:  # same transaction as the order
    session.add(OutboxEvent(event_type=type(event).__name__, payload=asdict(event)))


async def dispatch_next() -> bool:
    async with SessionLocal.begin() as session:
        row = await session.scalar(
            select(OutboxEvent)
            .where(OutboxEvent.status == "pending")
            .order_by(OutboxEvent.id)
            .limit(1)
            .with_for_update(skip_locked=True)  # PostgreSQL: many workers are safe
        )
        if row is None:
            return False
        for event_class, handler in _handlers[row.event_type]:
            await handler(session, event_class(**row.payload))
        row.status = "processed"  # same transaction as the handlers
        return True
```

### `app/orders/events.py`

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class OrderCancelled:
    order_id: int
```

### `app/orders/models.py`

```python
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str]
```

### `app/orders/exceptions.py`

```python
from app.shared.exceptions import NotFoundError


class OrderNotFoundError(NotFoundError):  # the shared handler answers 404
    def __init__(self):
        super().__init__("Order")


class OrderAlreadyShippedError(Exception): ...  # the handler of this module answers 409
```

### `app/orders/service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession

from app.orders.events import OrderCancelled
from app.orders.exceptions import OrderAlreadyShippedError, OrderNotFoundError
from app.orders.models import Order
from app.shared.outbox import add_event


async def cancel_order(session: AsyncSession, order_id: int) -> Order:
    order = await session.get(Order, order_id)
    if order is None:
        raise OrderNotFoundError()
    if order.status == "shipped":
        raise OrderAlreadyShippedError()
    if order.status == "cancelled":  # prevents a second refund
        return order
    order.status = "cancelled"
    add_event(session, OrderCancelled(order_id))
    await session.commit()  # the order and the event together
    return order
```

### `app/orders/schemas.py`

```python
from pydantic import BaseModel, ConfigDict


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # reads the fields of an object

    id: int
    status: str
```

### `app/orders/router.py`

```python
from fastapi import APIRouter

from app.db import SessionDep
from app.orders.schemas import OrderResponse
from app.orders.service import cancel_order

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/{order_id}/cancel")
async def cancel(order_id: int, session: SessionDep) -> OrderResponse:
    order = await cancel_order(session, order_id)
    return OrderResponse.model_validate(order)  # only the fields of the response
```

### `app/billing/models.py`

```python
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Refund(Base):
    __tablename__ = "refunds"
    order_id: Mapped[int] = mapped_column(primary_key=True)
```

### `app/billing/handlers.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession

from app.billing.models import Refund
from app.orders.events import OrderCancelled


async def refund_order(session: AsyncSession, event: OrderCancelled) -> None:
    session.add(Refund(order_id=event.order_id))
```

### `app/orders/exception_handlers.py`

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.orders.exceptions import OrderAlreadyShippedError


async def order_already_shipped_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": "Order already shipped"})


def add_order_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(OrderAlreadyShippedError, order_already_shipped_handler)
```

### `app/main.py`

```python
from fastapi import FastAPI

from app.orders.exception_handlers import add_order_exception_handlers
from app.orders.router import router
from app.shared.exception_handlers import add_shared_exception_handlers

app = FastAPI()
add_shared_exception_handlers(app)
add_order_exception_handlers(app)  # one line for each module
app.include_router(router)
```

### `app/worker.py`

```python
import asyncio
import logging

from app.billing.handlers import refund_order
from app.orders.events import OrderCancelled
from app.shared.outbox import dispatch_next, subscribe

subscribe(OrderCancelled, refund_order)  # connects the modules


async def main() -> None:
    while True:
        try:
            found = await dispatch_next()
        except Exception:  # rollback: the event stays in the outbox
            logging.exception("Event failed. The worker tries it again.")
            found = False
        if not found:
            await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
```

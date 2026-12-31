# CQRS

This is an addition. Use it on top of Layered, DDD + Hexagonal or Vertical slice, and only if a requirement needs it.

## When to use

- Reads and writes have very different shapes or load.
- Screens need data from many tables, and normal queries are too slow.
- Do not use it for simple CRUD.

## Flow

```text
WRITE
HTTP POST -> router -> CancelOrderHandler -> Order (rules)
                              |
                              +-> orders table
                              +-> order_summaries table (read model)

READ
HTTP GET  -> router -> list_orders -> order_summaries table
                                   (or the orders table, without a read table)
```

The read side does not use the domain model.

## Folder hierarchy

```text
app/
├── orders/
│   ├── commands/
│   │   └── cancel_order.py    # write
│   ├── domain/
│   │   ├── exceptions.py      # business errors
│   │   └── order.py           # entity, rules
│   ├── queries/
│   │   └── list_orders.py     # read
│   ├── read_models/           # only with a read table
│   │   └── order_summary.py   # read model table
│   ├── exception_handlers.py  # errors of orders -> HTTP errors
│   ├── models.py              # table
│   ├── router.py              # HTTP
│   └── schemas.py             # DTO: request and response
├── shared/
│   ├── exception_handlers.py  # common errors -> HTTP errors
│   └── exceptions.py          # common errors, such as not found
├── db.py                      # shared setup
└── main.py                    # starts the app
```

**Also add, if the app needs them:** `migrations/` and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `commands/` | One write in each file | The rules, the tables, `read_models/` |
| `queries/` | One read in each file | `read_models/`, or the tables if there is no read table. Also `schemas.py`. Never the rules |
| `schemas.py` | The DTOs. A command is a dataclass, not a DTO | Pydantic only |

## Good and Bad

- **Good:** you can optimize reads without a change to the rules.
- **Bad:** with a read table, you must keep two models in sync.

## Caution

- Start without a read table. A query reads the tables of the write side directly and returns a DTO. Then there is no `read_models/`, and nothing to keep in sync.
- Add a read table only if a query of the normal tables is too slow for a requirement. The code below shows this case, and its last part shows the form without a read table.
- `read_models/` has its own folder because `commands/` writes it and `queries/` reads it. Its data is a copy, so you can delete it and build it again.

## Code

The handler uses the session directly to keep the example short. Most projects put a repository there, as in DDD + Hexagonal. `app/db.py` is in `overview.md`.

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

### `app/orders/domain/exceptions.py`

```python
from app.shared.exceptions import NotFoundError


class OrderNotFoundError(NotFoundError):  # the shared handler answers 404
    def __init__(self):
        super().__init__("Order")


class OrderAlreadyShippedError(Exception): ...  # the handler of this module answers 409
```

### `app/orders/domain/order.py`

```python
from dataclasses import dataclass

from app.orders.domain.exceptions import OrderAlreadyShippedError


@dataclass
class Order:
    id: int
    status: str

    def cancel(self) -> None:
        if self.status == "shipped":
            raise OrderAlreadyShippedError()
        self.status = "cancelled"
```

### `app/orders/models.py`

```python
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class OrderModel(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str]
```

### `app/orders/read_models/order_summary.py`

```python
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class OrderSummary(Base):  # shaped for the screen
    __tablename__ = "order_summaries"
    order_id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str]
```

### `app/orders/commands/cancel_order.py`

```python
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.orders.domain.exceptions import OrderNotFoundError
from app.orders.domain.order import Order
from app.orders.models import OrderModel
from app.orders.read_models.order_summary import OrderSummary


@dataclass(frozen=True)
class CancelOrderCommand:
    order_id: int


class CancelOrderHandler:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def handle(self, command: CancelOrderCommand) -> None:
        model = await self.session.get(OrderModel, command.order_id)
        if model is None:
            raise OrderNotFoundError()
        order = Order(id=model.id, status=model.status)
        order.cancel()
        await self.session.merge(OrderModel(id=order.id, status=order.status))
        await self.session.merge(  # update the read model
            OrderSummary(order_id=order.id, label=f"#{order.id} {order.status}")
        )
        await self.session.commit()  # both tables together
```

### `app/orders/schemas.py`

```python
from pydantic import BaseModel, ConfigDict, Field


class OrderSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # reads the fields of an object

    id: int = Field(validation_alias="order_id")  # a different name in the read model
    label: str
```

### `app/orders/queries/list_orders.py`

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orders.read_models.order_summary import OrderSummary
from app.orders.schemas import OrderSummaryResponse


async def list_orders(session: AsyncSession) -> list[OrderSummaryResponse]:
    rows = await session.scalars(select(OrderSummary))
    return [OrderSummaryResponse.model_validate(row) for row in rows]
```

### `app/orders/router.py`

```python
from fastapi import APIRouter

from app.db import SessionDep
from app.orders.commands.cancel_order import CancelOrderCommand, CancelOrderHandler
from app.orders.queries.list_orders import list_orders
from app.orders.schemas import OrderSummaryResponse

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/{order_id}/cancel", status_code=204)
async def cancel(order_id: int, session: SessionDep) -> None:
    await CancelOrderHandler(session).handle(CancelOrderCommand(order_id))


@router.get("")
async def get_orders(session: SessionDep) -> list[OrderSummaryResponse]:
    return await list_orders(session)
```

### `app/orders/exception_handlers.py`

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.orders.domain.exceptions import OrderAlreadyShippedError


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

### Without a read table

The query selects from `orders` and returns a DTO. These two files change. Also remove `read_models/`, and the `OrderSummary` lines from `cancel_order.py`. The router stays the same.

```python
# app/orders/schemas.py
from pydantic import BaseModel, ConfigDict


class OrderSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # reads the fields of a row

    id: int
    status: str
```

```python
# app/orders/queries/list_orders.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orders.models import OrderModel
from app.orders.schemas import OrderSummaryResponse


async def list_orders(session: AsyncSession) -> list[OrderSummaryResponse]:
    rows = await session.execute(select(OrderModel.id, OrderModel.status))  # only the fields of the screen
    return [OrderSummaryResponse.model_validate(row) for row in rows]
```

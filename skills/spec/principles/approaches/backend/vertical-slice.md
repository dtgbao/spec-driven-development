# Vertical slice

## When to use

- The project has many features that change independently.
- Several developers work at the same time and must not block each other.
- Features share few rules.

## Flow

```text
HTTP -> cancel_order/router -> cancel_order/handler (rules) -> DB
HTTP -> create_order/router -> create_order/handler (rules) -> DB
```

Each feature owns its full path. Slices do not call each other.

## Folder hierarchy

```text
app/
├── features/
│   └── cancel_order/
│       ├── handler.py     # rules, database access
│       ├── router.py      # HTTP
│       └── schemas.py     # DTO: request and response
├── models/
│   └── order.py           # table, all slices use it
├── db.py                  # shared setup
├── exception_handlers.py  # business errors -> HTTP errors
├── exceptions.py          # business errors, all slices use them
└── main.py                # starts the app
```

**Also add, if the app needs them:** `migrations/` and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `features/<feature>/` | The full path of one feature, with its own DTOs | `models/`, `db.py`, `exceptions.py`. Never another slice |
| `models/` | The tables, and a rule that two slices need | `db.py` |

## Good and Bad

- **Good:** you change one feature in one folder.
- **Bad:** slices can repeat the same rule.

## Code

`app/db.py` is in `overview.md`.

### `app/models/order.py`

```python
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str]
```

### `app/exceptions.py`

```python
class OrderNotFoundError(Exception): ...


class OrderAlreadyShippedError(Exception): ...
```

### `app/features/cancel_order/schemas.py`

```python
from pydantic import BaseModel, ConfigDict


class CancelOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # reads the fields of an object

    id: int
    status: str
```

### `app/features/cancel_order/handler.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import OrderAlreadyShippedError, OrderNotFoundError
from app.models.order import Order


async def handle(session: AsyncSession, order_id: int) -> Order:
    order = await session.get(Order, order_id)
    if order is None:
        raise OrderNotFoundError()
    if order.status == "shipped":  # the rule is in the slice
        raise OrderAlreadyShippedError()
    order.status = "cancelled"
    await session.commit()  # one commit for each use case
    return order
```

### `app/features/cancel_order/router.py`

```python
from fastapi import APIRouter

from app.db import SessionDep
from app.features.cancel_order.handler import handle
from app.features.cancel_order.schemas import CancelOrderResponse

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/{order_id}/cancel")
async def cancel(order_id: int, session: SessionDep) -> CancelOrderResponse:
    order = await handle(session, order_id)
    return CancelOrderResponse.model_validate(order)  # only the fields of the response
```

### `app/exception_handlers.py`

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.exceptions import OrderAlreadyShippedError, OrderNotFoundError


async def order_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Order not found"})


async def order_already_shipped_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": "Order already shipped"})


def add_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(OrderNotFoundError, order_not_found_handler)
    app.add_exception_handler(OrderAlreadyShippedError, order_already_shipped_handler)
```

### `app/main.py`

```python
from fastapi import FastAPI

from app.exception_handlers import add_exception_handlers
from app.features.cancel_order.router import router as cancel_order_router

app = FastAPI()
add_exception_handlers(app)
app.include_router(cancel_order_router)  # one line for each slice
```

# Layered

## When to use

- The project is mostly CRUD.
- The team is small, or you need a first version quickly.
- The rules are few and simple.

## Flow

```text
HTTP -> router -> OrderService (rules) -> OrderRepository -> DB
```

Each layer calls only the layer below it.

## Folder hierarchy

```text
app/
├── models/
│   └── order.py             # table
├── repositories/
│   └── order_repository.py  # database access
├── routers/
│   └── orders.py            # HTTP
├── schemas/
│   └── order.py             # DTO: request and response
├── services/
│   └── order_service.py     # rules
├── db.py                    # shared setup
├── exception_handlers.py    # business errors -> HTTP errors
├── exceptions.py            # business errors
└── main.py                  # starts the app
```

**Also add, if the app needs them:** `migrations/` and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `routers/` | One thin function for each route, and the function that builds its service | `services/`, `schemas/`. `repositories/` and `db.py` only to build the service |
| `schemas/` | The DTOs of the requests and the responses | Pydantic only |
| `services/` | Each rule | `repositories/`, `models/`, `exceptions.py`. `schemas/` only for an input with many fields |
| `repositories/` | Each query | `models/` |
| `models/` | The tables | `db.py` |

## Good and Bad

- **Good:** simple and well known.
- **Bad:** rules can spread across many services.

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

### `app/repositories/order_repository.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order


class OrderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, order_id: int) -> Order | None:
        return await self.session.get(Order, order_id)
```

### `app/schemas/order.py`

```python
from pydantic import BaseModel, ConfigDict


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # reads the fields of an object

    id: int
    status: str
```

### `app/services/order_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import OrderAlreadyShippedError, OrderNotFoundError
from app.models.order import Order
from app.repositories.order_repository import OrderRepository


class OrderService:
    def __init__(self, session: AsyncSession, repo: OrderRepository):
        self.session = session
        self.repo = repo

    async def cancel(self, order_id: int) -> Order:
        order = await self.repo.get(order_id)
        if order is None:
            raise OrderNotFoundError()
        if order.status == "shipped":  # the rule is in the service
            raise OrderAlreadyShippedError()
        order.status = "cancelled"
        await self.session.commit()  # one commit for each use case
        return order
```

### `app/routers/orders.py`

```python
from fastapi import APIRouter, Depends

from app.db import SessionDep
from app.repositories.order_repository import OrderRepository
from app.schemas.order import OrderResponse
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])


def get_order_service(session: SessionDep) -> OrderService:
    return OrderService(session, OrderRepository(session))


@router.post("/{order_id}/cancel")
async def cancel(order_id: int, service: OrderService = Depends(get_order_service)) -> OrderResponse:
    order = await service.cancel(order_id)
    return OrderResponse.model_validate(order)  # only the fields of the response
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
from app.routers.orders import router

app = FastAPI()
add_exception_handlers(app)
app.include_router(router)
```

# DDD + Hexagonal

DDD gives the domain model. Hexagonal isolates it with ports and adapters.

## When to use

- The project has many business rules, states and domain terms.
- The rules change often and need fast unit tests.
- The project must live for years, or you may replace the database or an external service.

## Flow

```text
HTTP -> router -> CancelOrderUseCase -> Order (rules)
                          |
                   OrderRepository (port)
                          ^
              SqlAlchemyOrderRepository (adapter) -> DB
```

The domain does not import FastAPI or SQLAlchemy. The adapter commits in `save`, so the use case knows no session and no transaction.

## Folder hierarchy

```text
app/
├── orders/
│   ├── application/
│   │   └── use_cases/
│   │       └── cancel_order.py    # use case
│   ├── domain/
│   │   ├── exceptions.py          # business errors
│   │   ├── order.py               # entity, rules
│   │   └── order_repository.py    # OrderRepository (port)
│   ├── infrastructure/
│   │   ├── models.py              # table
│   │   └── order_repository.py    # SqlAlchemyOrderRepository (adapter)
│   └── presentation/
│       ├── exception_handlers.py  # errors of orders -> HTTP errors
│       ├── router.py              # HTTP
│       └── schemas.py             # DTO: request and response
├── shared/
│   ├── exception_handlers.py      # common errors -> HTTP errors
│   └── exceptions.py              # common errors, such as not found
├── db.py                          # shared setup
└── main.py                        # starts the app
```

**Also add, if the app needs them:** `migrations/` and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `domain/` | Each rule, as a method of its entity | Only `shared/exceptions.py`, no framework |
| `application/` | The steps of a use case | `domain/` |
| `infrastructure/` | The adapter of each port | `domain/`, `db.py` |
| `presentation/` | The routes, the DTOs, the handlers of the errors of this module, and the place that connects the adapters | `application/`, `infrastructure/`, the errors of `domain/` |
| `shared/` | The common errors and their handlers | Nothing of a module |

## Good and Bad

- **Good:** you can test the rules without FastAPI or a database.
- **Bad:** you must map between domain objects and table objects. SQLAlchemy imperative mapping can remove this step.

## Caution

- The domain and the use cases do not import a DTO. If a use case has many inputs, give it a dataclass from `application/`.
- Do not use a request-scoped commit with this approach. `save` commits.
- A use case changes one entity with its parts, and calls `save` one time, as the last step.
- If two entities must change together, make them one aggregate, or change the second one after an event.
- If a requirement needs two aggregates in one transaction, use a **unit of work**. Then the use case commits, and `save` does not. All use cases of that module use it, because they share its adapters. The other modules do not change.
- With Event-driven, `save` also writes the events of the entity to the outbox. The order and the event are then in one transaction.

## Code

`app/db.py` is in `overview.md`.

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
class Order:  # aggregate root
    id: int
    status: str

    def cancel(self) -> None:
        if self.status == "shipped":  # the rule is in the entity
            raise OrderAlreadyShippedError()
        self.status = "cancelled"
```

### `app/orders/domain/order_repository.py`

```python
from typing import Protocol

from app.orders.domain.order import Order


class OrderRepository(Protocol):  # port
    async def get(self, order_id: int) -> Order | None: ...
    async def save(self, order: Order) -> None: ...
```

### `app/orders/application/use_cases/cancel_order.py`

```python
from app.orders.domain.exceptions import OrderNotFoundError
from app.orders.domain.order import Order
from app.orders.domain.order_repository import OrderRepository


class CancelOrderUseCase:
    def __init__(self, repo: OrderRepository):
        self.repo = repo

    async def execute(self, order_id: int) -> Order:
        order = await self.repo.get(order_id)
        if order is None:
            raise OrderNotFoundError()
        order.cancel()
        await self.repo.save(order)  # the last step: it also commits
        return order
```

### `app/orders/infrastructure/models.py`

```python
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class OrderModel(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str]
```

### `app/orders/infrastructure/order_repository.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession

from app.orders.domain.order import Order
from app.orders.infrastructure.models import OrderModel


def to_entity(model: OrderModel) -> Order:
    return Order(id=model.id, status=model.status)


def to_model(order: Order) -> OrderModel:  # copy all fields here
    return OrderModel(id=order.id, status=order.status)


class SqlAlchemyOrderRepository:  # adapter: implements the port
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, order_id: int) -> Order | None:
        model = await self.session.get(OrderModel, order_id)
        return to_entity(model) if model else None

    async def save(self, order: Order) -> None:
        await self.session.merge(to_model(order))  # insert or update
        await self.session.commit()  # one save, one transaction
```

### `app/orders/presentation/schemas.py`

```python
from pydantic import BaseModel, ConfigDict


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # reads the fields of an object

    id: int
    status: str
```

### `app/orders/presentation/router.py`

```python
from fastapi import APIRouter, Depends

from app.db import SessionDep
from app.orders.application.use_cases.cancel_order import CancelOrderUseCase
from app.orders.infrastructure.order_repository import SqlAlchemyOrderRepository
from app.orders.presentation.schemas import OrderResponse

router = APIRouter(prefix="/orders", tags=["orders"])


def get_cancel_order(session: SessionDep) -> CancelOrderUseCase:
    return CancelOrderUseCase(SqlAlchemyOrderRepository(session))


@router.post("/{order_id}/cancel")
async def cancel(order_id: int, use_case: CancelOrderUseCase = Depends(get_cancel_order)) -> OrderResponse:
    order = await use_case.execute(order_id)
    return OrderResponse.model_validate(order)  # entity -> DTO
```

### `app/orders/presentation/exception_handlers.py`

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

from app.orders.presentation.exception_handlers import add_order_exception_handlers
from app.orders.presentation.router import router
from app.shared.exception_handlers import add_shared_exception_handlers

app = FastAPI()
add_shared_exception_handlers(app)
add_order_exception_handlers(app)  # one line for each module
app.include_router(router)
```

### With a unit of work

Use it only if one use case must save two aggregates in one transaction. Here, each cancelled order needs a refund. `Refund` has the same files as `Order`: an entity, a port, a table and an adapter.

It is for one module, and has only the repositories of that module. Remove `commit()` from `save` of each adapter in the module. Then add the port and its adapter, and change the use case and the router.

```python
# app/orders/application/unit_of_work.py
from typing import Protocol

from app.orders.domain.order_repository import OrderRepository
from app.orders.domain.refund_repository import RefundRepository


class UnitOfWork(Protocol):  # port
    orders: OrderRepository
    refunds: RefundRepository

    async def commit(self) -> None: ...
```

```python
# app/orders/infrastructure/unit_of_work.py
from sqlalchemy.ext.asyncio import AsyncSession

from app.orders.domain.order_repository import OrderRepository
from app.orders.domain.refund_repository import RefundRepository
from app.orders.infrastructure.order_repository import SqlAlchemyOrderRepository
from app.orders.infrastructure.refund_repository import SqlAlchemyRefundRepository


class SqlAlchemyUnitOfWork:  # adapter: all repositories share one session
    def __init__(self, session: AsyncSession):
        self.session = session
        self.orders: OrderRepository = SqlAlchemyOrderRepository(session)
        self.refunds: RefundRepository = SqlAlchemyRefundRepository(session)

    async def commit(self) -> None:
        await self.session.commit()
```

```python
# app/orders/application/use_cases/cancel_order.py
from app.orders.application.unit_of_work import UnitOfWork
from app.orders.domain.exceptions import OrderNotFoundError
from app.orders.domain.order import Order
from app.orders.domain.refund import Refund


class CancelOrderUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def execute(self, order_id: int) -> Order:
        order = await self.uow.orders.get(order_id)
        if order is None:
            raise OrderNotFoundError()
        order.cancel()
        await self.uow.orders.save(order)
        await self.uow.refunds.save(Refund(order_id=order.id))
        await self.uow.commit()  # the last step: both, or none
        return order
```

```python
# app/orders/presentation/router.py
def get_cancel_order(session: SessionDep) -> CancelOrderUseCase:
    return CancelOrderUseCase(SqlAlchemyUnitOfWork(session))
```

An error before `commit()` saves nothing, because `get_session` closes the session.

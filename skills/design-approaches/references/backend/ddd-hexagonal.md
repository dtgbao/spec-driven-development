# DDD + Hexagonal

DDD gives the domain model. Hexagonal isolates it with ports and adapters.

## When to use

- The project has many business rules, states and domain terms.
- The rules change often and need fast unit tests.
- The project must live for years, or you may replace the database or an external service.

## Flow

```text
HTTP -> router -> CancelOrderUseCase -> Order (rules)
                     |          |
                     |          +-> UnitOfWork (port: only commit)
                     |                       ^
              OrderRepository (port)         |
                     ^                       |
   SqlAlchemyOrderRepository (adapter) -> session -> DB
```

The domain and the use cases do not import FastAPI or SQLAlchemy. The use case commits one time, as the last step. The session already has `commit()`, so `UnitOfWork` needs no adapter.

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
│   ├── exceptions.py              # common errors, such as not found
│   └── unit_of_work.py            # UnitOfWork (port), one for the full app
├── db.py                          # shared setup
└── main.py                        # starts the app
```

**Also add, if the app needs them:** `migrations/` and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `domain/` | Each rule, as a method of its entity | Only `shared/exceptions.py`, no framework |
| `application/` | The steps of a use case, and the commit | `domain/`, `shared/unit_of_work.py` |
| `infrastructure/` | The adapter of each port | `domain/`, `db.py`, the repository of another module |
| `presentation/` | The routes, the DTOs, the handlers of the errors of this module, and the place that connects the adapters | `application/`, `infrastructure/`, the errors of `domain/` |
| `shared/` | The common errors and their handlers, and the port `UnitOfWork` | Nothing of a module |

## Good and Bad

- **Good:** you can test the rules and the use cases without FastAPI or a database.
- **Bad:** you must map between domain objects and table objects. SQLAlchemy imperative mapping can remove this step.

## Caution

- The domain and the use cases do not import a DTO. If a use case has many inputs, give it a dataclass from `application/`.
- Do not use a request-scoped commit with this approach. The use case commits, and `save` does not.
- Give the repositories and `uow` the same session. The router connects them, and a worker does the same with its own session.
- A forgotten commit saves nothing and gives no error. Test each use case that writes with a fake `UnitOfWork`, and check that it commits. A use case that only reads gets no `uow`.
- A use case changes one aggregate: an entity with its parts. If two must change together, make them one aggregate, or change the second one after an event. If a requirement needs both in one transaction, give the use case both repositories. It still commits one time.
- To read another module, use a port of your own module. Its adapter calls the repository of the other module, and returns only the data that your module needs.
- To change another module, use an event (`event-driven.md`). Use the same commit only if a requirement says that the second change cannot come later, and the user selects it. Then an adapter calls the entity and `save` of the other module, and the use case commits. If this occurs often, the two modules are one module.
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

### `app/shared/unit_of_work.py`

```python
from typing import Protocol


class UnitOfWork(Protocol):  # port: AsyncSession fits it, so it has no adapter
    async def commit(self) -> None: ...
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
from app.shared.unit_of_work import UnitOfWork


class CancelOrderUseCase:
    def __init__(self, orders: OrderRepository, uow: UnitOfWork):
        self.orders = orders
        self.uow = uow

    async def execute(self, order_id: int) -> Order:
        order = await self.orders.get(order_id)
        if order is None:
            raise OrderNotFoundError()
        order.cancel()
        await self.orders.save(order)
        await self.uow.commit()  # the last step: all changes, or none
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
        await self.session.merge(to_model(order))  # insert or update, no commit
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
    return CancelOrderUseCase(SqlAlchemyOrderRepository(session), uow=session)  # the same session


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

### Read another module

Here, a new order must be in the credit limit of its customer. `orders` says what it needs in its own port. Only the adapter knows that `customers` exists.

```python
# app/orders/domain/credit_limits.py
from typing import Protocol


class CreditLimits(Protocol):  # port, in the words of orders
    async def limit_cents(self, customer_id: int) -> int: ...
```

```python
# app/orders/infrastructure/credit_limits.py
from sqlalchemy.ext.asyncio import AsyncSession

from app.customers.infrastructure.customer_repository import SqlAlchemyCustomerRepository


class CustomerCreditLimits:  # adapter: the only file of orders that knows customers
    def __init__(self, session: AsyncSession):
        self.customers = SqlAlchemyCustomerRepository(session)

    async def limit_cents(self, customer_id: int) -> int:
        customer = await self.customers.get(customer_id)
        return customer.credit_limit_cents if customer else 0  # an unknown customer has no credit
```

The router gives the adapter to the use case, as it does with the repository.

# Backend design approaches

Each file shows the same use case: **cancel an order**. Business rule: you cannot cancel an order that is shipped. The examples use FastAPI.

## Approaches

Select one of the first three.

| Approach | File | Use it when |
|---|---|---|
| Layered (default) | `layered.md` | The project is mostly CRUD |
| DDD + Hexagonal | `ddd-hexagonal.md` | There are many business rules |
| Vertical slice | `vertical-slice.md` | Features change independently |

These two are additions. Use one on top of the selected approach, and only if a requirement needs it.

| Addition | File | Use it when |
|---|---|---|
| CQRS | `cqrs.md` | Reads and writes are very different |
| Event-driven | `event-driven.md` | One action starts work in other modules |

A library or a command with no server has its code in `src/<package>/`.

## Who commits

| Choice | How | Better when |
|---|---|---|
| **The service** (default) | The service or the handler commits one time for each use case | A job or an event follows the commit |
| **The use case, through a port** (only DDD + Hexagonal) | The use case calls `uow.commit()` one time, as the last step. The port `UnitOfWork` has only `commit()`, and it gets the session | The use case must not import the data library |
| Request-scoped | `get_session` commits after the route returns. No other code commits | One request changes many repositories, and nothing runs after the commit |

```text
request -> open session -> router -> service, repository -> commit -> response
                                        |
                                     error -> rollback -> exception handler -> error response
```

- All changes of a use case are saved, or none.
- Routers and repositories do not call `commit()`.
- Do not offer the request-scoped commit for DDD + Hexagonal.
- Routers do not catch business errors. The exception handlers change them to HTTP errors, such as `404`. The rollback occurs first.
- If you need a new ID before the commit, call `await session.flush()`.
- Workers and CLI commands have no request. They open their own session with `async with SessionLocal() as session:`, and the service or the use case commits. If no called code commits, use `async with SessionLocal.begin() as session:`.
- Lazy loading does not work with `AsyncSession`. Load related rows with `selectinload`.
- For PostgreSQL, use `postgresql+asyncpg://` in the URL.
- Async does not make one query faster. It helps when many requests wait for the database at the same time, and it needs an async driver.

## Who handles an error

| Error | Handler |
|---|---|
| A common error, such as not found | One handler in `app/shared/exception_handlers.py`. The error of a module extends `NotFoundError`, and needs no handler |
| An error of one module | `exception_handlers.py` of that module |

- `main.py` has one line for the shared handlers, and one line for each module.
- A module can have its own handler for a common error, if its response needs more data. FastAPI takes the handler of the nearest class.
- An error goes into `app/shared/` only if two modules need it.
- Layered and Vertical slice have no modules, so `app/exception_handlers.py` has all handlers. If this file grows, divide it by domain in the same way.

## Where the DTOs live

A DTO is the form of a request or a response. In Python, it is a Pydantic model.

| Approach | File | Who can import it |
|---|---|---|
| Layered | `app/schemas/<name>.py` | `routers/`. `services/` only for an input with many fields |
| DDD + Hexagonal | `app/<module>/presentation/schemas.py` | `presentation/` |
| Vertical slice | `app/features/<feature>/schemas.py` | That slice |
| CQRS | `app/<module>/schemas.py` | `router.py`, and `queries/` for its result |
| Event-driven | `app/<module>/schemas.py` | `router.py` |

```python
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Cents = Annotated[int, Field(gt=0)]  # one rule for the form, used by many fields


class CreateOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # an unknown field gives 422

    customer_id: int
    total_cents: Cents


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # reads the fields of an object

    id: int
    status: str
```

- **One class for each direction:** the request and the response are two classes. Thus a private field cannot go out by accident.
- **Object to DTO:** set `from_attributes=True`, and call `OrderResponse.model_validate(order)`. `OrderResponse(**order)` fails, because an object is not a dict.
- **Different name:** use `Field(validation_alias="order_id")`. For a different type, such as `Money`, map the field by hand.
- **Return type:** write `-> OrderResponse` on the route. FastAPI uses it for the docs and removes all other fields. Use `response_model=` only if the route returns a different type.
- **Unknown field:** Pydantic ignores it by default, so a wrong name gets no error. `extra="forbid"` on a request refuses it.
- **Form or business rule:** a DTO checks the form, such as "more than 0". A rule that needs stored data stays in the service or the entity. A validator makes no query.
- **`PATCH`:** make each field optional, and use `body.model_dump(exclude_unset=True)`. It has only the fields that the client sent.
- **Related rows:** load them in the query before `model_validate`. It reads each attribute, and lazy loading fails with `AsyncSession`.
- **JSON text from another system:** use `model_validate_json(text)`. This DTO stays in the adapter that calls the system.
- **Commands and events** are frozen dataclasses. They are not a part of the API.

## Other languages and frameworks

The approaches work in all languages, but some frameworks make an approach easier or harder.

The approaches are about how you divide code and which way dependencies point. A floor plan is the same in brick or wood; only the building technique changes.

- **NestJS, Spring, ASP.NET Core:** dependency injection is built in, so Hexagonal and CQRS are easy. NestJS has an official CQRS package.
- **FastAPI, Express:** they set almost no structure. You can use any approach, but you must keep the rules yourself.
- **Django, Rails, Laravel:** the ORM model is the center. Layered fits well, and Hexagonal works against the framework.
- **React:** Vertical slice fits well, as one folder for each feature. DDD is rarely useful in the UI.

In TypeScript, a port is an `interface`. In Python, it is a `Protocol` or an abstract class (`ABC`).

The port `UnitOfWork` of DDD + Hexagonal depends on the data library:

- **Its session or transaction has the method of the port, and the language compares the shape:** pass it itself, as in the example.
- **The language needs `implements`, and the app has its own session class, such as a `DbContext` in C#:** this class declares the port. Give the method of the port the name that the library uses.
- **The names differ, or you cannot change the class of the session:** write one small adapter for the full app.
- **It has only transactions with a callback, such as Prisma:** the port has one method that runs the steps in a transaction, and gives them the repositories of that transaction.

## Code

### `app/db.py`

Shared setup. All examples use this file. It does not commit.

```python
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

engine = create_async_engine("sqlite+aiosqlite:///orders.db")
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase): ...


async def get_session():
    async with SessionLocal() as session:
        yield session  # an error before the commit saves nothing


SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

To make the tables, import the model files, then run this one time:

```text
async with engine.begin() as conn:
    await conn.run_sync(Base.metadata.create_all)
```

### `app/db.py` with a request-scoped commit

Use it only if the user selected it, and never with DDD + Hexagonal. Then remove each `commit()` from the services and the handlers. `OrderService` no longer needs the session.

```python
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

engine = create_async_engine("sqlite+aiosqlite:///orders.db")
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase): ...


async def get_session():
    async with SessionLocal() as session:
        try:
            yield session  # the request runs here
            await session.commit()  # one commit for each request
        except Exception:
            await session.rollback()
            raise


SessionDep = Annotated[AsyncSession, Depends(get_session, scope="function")]
```

`scope="function"` makes FastAPI commit **before** it sends the response. With the default scope, the client can get `200` when the commit fails. This option needs FastAPI 0.121 or later.

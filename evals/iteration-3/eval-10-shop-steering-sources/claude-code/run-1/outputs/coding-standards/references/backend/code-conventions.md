# Backend code conventions

Module layout and handler style of `backend/app/`.
Read [api-standards](../api-standards.md) for the request and response form, and [data-access](../data-access.md) for queries.

Applies to: `backend/app/**/*.py`

| ID | Impact | Rule |
|---|---|---|
| `be-code-router-per-resource` | HIGH | Put the routes of each resource in one module with its own `router`, and register it in `main.py` |
| `be-code-sync-handlers` | HIGH | Declare route handlers with `def`, not `async def`, while the app uses the sync SQLAlchemy `Session` |
| `be-code-module-layout` | MEDIUM | Keep ORM models in `models.py`, Pydantic schemas in `schemas.py`, and the engine and `get_db` in `db.py` |

## `be-code-router-per-resource`: Put the routes of each resource in one module with its own `router`, and register it in `main.py` (HIGH)

- Routes added to `main.py` make it a second place that owns routes. Reviewers then look in two files.
- Each resource module (`cart.py`, `orders.py`) keeps its own routes.
- Helpers that only one resource uses stay beside them, such as `cart_out`.

**Incorrect (a route in `main.py`):**

```python
# backend/app/main.py
app = FastAPI()

@app.get("/wishlist")
def get_wishlist(): ...
```

**Correct (a module with a router, included by `main.py`):**

```python
# backend/app/main.py
from app import cart, catalog, checkout, orders

app = FastAPI()
app.include_router(catalog.router)
app.include_router(cart.router)
```

## `be-code-sync-handlers`: Declare route handlers with `def`, not `async def`, while the app uses the sync SQLAlchemy `Session` (HIGH)

- An `async def` handler that calls a blocking database driver stalls the event loop. Every other request waits.
- FastAPI runs a plain `def` handler in a threadpool, so the sync `Session` is safe there.
- The docs say plain `def` is for libraries with no `await` support, "currently the case for most database libraries".

**Incorrect (`async def` around a blocking query):**

```python
@router.get("/orders", response_model=list[OrderOut])
async def list_orders(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    return db.scalars(select(Order).where(Order.session_id == guest.id)).all()
```

**Correct (`def`, as in `backend/app/orders.py`):**

```python
@router.get("/orders", response_model=list[OrderOut])
def list_orders(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    ...
```

## `be-code-module-layout`: Keep ORM models in `models.py`, Pydantic schemas in `schemas.py`, and the engine and `get_db` in `db.py` (MEDIUM)

- A schema defined inside a route module forces other routes to import that module.
- That import soon becomes circular.
- `Order` and `OrderOut` have different jobs. The ORM class maps a table, and the schema fixes the JSON.

**Incorrect (a schema inside a route module):**

```python
# backend/app/cart.py
class CartOut(BaseModel):
    lines: list[CartLineOut]
```

**Correct (schemas in one module, imported by the routes):**

```python
# backend/app/cart.py
from app.schemas import AddLine, CartLineOut, CartOut, SetQuantity
```

## Reference

- FastAPI, Concurrency and async / await: https://fastapi.tiangolo.com/async/

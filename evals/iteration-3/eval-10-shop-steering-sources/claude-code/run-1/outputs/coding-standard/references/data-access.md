# Data access

SQLAlchemy 2.0 models, queries, transactions and Alembic migrations on Postgres. The checkout flow is the reason for most rules here.

| ID | Impact | Rule |
|---|---|---|
| `data-conditional-stock-update` | CRITICAL | Lower stock with one conditional UPDATE and check the row count |
| `data-checkout-one-transaction` | CRITICAL | Run checkout in one transaction: lock the session row, roll back before each refusal, commit once |
| `data-money-numeric` | CRITICAL | Store money as Numeric(10, 2), and add it as Decimal |
| `data-db-constraints` | HIGH | Put each invariant in a CHECK constraint, in the model and in the migration |
| `data-sync-handlers` | HIGH | Declare route functions with def, because the SQLAlchemy session is synchronous |
| `data-sqlalchemy-2-style` | HIGH | Write queries with select, update and delete, and map models with Mapped |
| `data-session-dependency` | HIGH | Get the database session from get_db, written as db: Session = Depends(get_db) |
| `data-migration-per-change` | HIGH | Change the schema only with a numbered Alembic migration that has a downgrade |
| `data-price-snapshot` | HIGH | Copy the unit price into the order line at checkout |
| `data-seed-idempotent` | MEDIUM | Write seed data with INSERT ... ON CONFLICT DO NOTHING |

## `data-conditional-stock-update`: Lower stock with one conditional UPDATE and check the row count

**Impact:** CRITICAL. Read, subtract, write lets two checkouts take the last unit. `UPDATE ... WHERE stock >= quantity` is atomic, and `CHECK (stock >= 0)` is the second guard. A row count of 0 means the stock is short.

**Incorrect (read-modify-write on the ORM object):**

```python
product = db.get(Product, product_id)
if product.stock < quantity:
    raise HTTPException(409, f"not enough stock: {product.name}")
product.stock -= quantity
```

**Correct (the guard is in the UPDATE):**

```python
result = db.execute(
    update(Product)
    .where(Product.id == product_id, Product.stock >= quantity)
    .values(stock=Product.stock - quantity)
)
if result.rowcount == 0:
    db.rollback()
    raise HTTPException(409, f"not enough stock: {name}")
```

## `data-checkout-one-transaction`: Run checkout in one transaction: lock the session row, roll back before each refusal, commit once

**Impact:** CRITICAL. Locking the `GuestSession` row makes a double submit wait and then see an empty cart. A rollback before each refusal also undoes the stock of the earlier lines. The only commit is the last step.

**Incorrect (no lock, and a refusal after the stock was lowered):**

```python
rows = db.execute(select(CartLine.quantity, Product)...).all()
...
if not charge(total):
    raise HTTPException(402, "payment failed")
```

**Correct (lock first, roll back, then refuse):**

```python
db.execute(select(GuestSession.id).where(GuestSession.id == session_id).with_for_update())
...
if not charge(total):
    db.rollback()
    raise HTTPException(402, "payment failed")
...
db.commit()
```

## `data-money-numeric`: Store money as Numeric(10, 2), and add it as Decimal

**Impact:** CRITICAL. A float column or a float sum gives results such as 0.30000000000000004. Prices, order totals and unit prices use `Numeric(10, 2)` in the model and in the migration.

**Incorrect (a float column and a float sum):**

```python
price: Mapped[float] = mapped_column(Float)
total = sum(float(price) * quantity for ...)
```

**Correct (`Decimal` in the model, and a `Decimal` total):**

```python
price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
...
total = Decimal("0")
for quantity, product_id, name, price in lines:
    total += price * quantity
```

## `data-db-constraints`: Put each invariant in a CHECK constraint, in the model and in the migration

**Impact:** HIGH. The database is the last guard when two requests run at the same time: `price > 0`, `stock >= 0` and `quantity >= 1`. A constraint only in Python is skipped by a second writer.

**Incorrect (the rule only in a route):**

```python
stock: Mapped[int]   # no constraint, the route checks it
```

**Correct (the same constraint in `models.py` and in `0002_products.py`):**

```python
__table_args__ = (CheckConstraint("price > 0"), CheckConstraint("stock >= 0"))

# alembic/versions/0002_products.py
sa.CheckConstraint("price > 0"),
sa.CheckConstraint("stock >= 0"),
```

## `data-sync-handlers`: Declare route functions with def, because the SQLAlchemy session is synchronous

**Impact:** HIGH. FastAPI runs a `def` route in a threadpool. An `async def` route that calls the sync session blocks the event loop for every request.

**Incorrect (`async def` with a blocking database call):**

```python
@router.get("/cart", response_model=CartOut)
async def get_cart(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    return cart_out(db, guest.id)
```

**Correct (a plain `def`):**

```python
@router.get("/cart", response_model=CartOut)
def get_cart(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    return cart_out(db, guest.id)
```

## `data-sqlalchemy-2-style`: Write queries with select, update and delete, and map models with Mapped

**Impact:** HIGH. SQLAlchemy 2.0 calls the `Session.query()` API legacy. The code uses `select()`, `update()`, `db.execute()` and `db.scalars()`, and `Mapped[...]` with `mapped_column()`. One style keeps the queries easy to read side by side.

**Incorrect (the legacy Query API (the old form in `checkout.py`)):**

```python
db.query(CartLine).filter(CartLine.session_id == session_id).delete()
```

**Correct (the 2.0 form):**

```python
db.execute(delete(CartLine).where(CartLine.session_id == session_id))
```

## `data-session-dependency`: Get the database session from get_db, written as db: Session = Depends(get_db)

**Impact:** HIGH. `get_db` opens one session for each request and closes it in `finally`. A route never builds `SessionLocal()` itself. Every route writes the dependency as a default value. The FastAPI docs prefer `Annotated`, but one form in all modules is easier to read, and mixing both forms is worse.

**Incorrect (a session made inside the route):**

```python
@router.get("/products")
def list_products(q: str = ""):
    db = SessionLocal()
    ...
```

**Correct (the dependency):**

```python
@router.get("/products", response_model=list[ProductOut])
def list_products(q: str = "", db: Session = Depends(get_db)):
    ...
```

## `data-migration-per-change`: Change the schema only with a numbered Alembic migration that has a downgrade

**Impact:** HIGH. The test suite builds its database with `alembic upgrade head`, so a model change without a migration fails the tests. Each file is named `NNNN_<name>.py`, its docstring is the name, and `down_revision` points to the one before.

**Incorrect (the schema made from the models):**

```python
Base.metadata.create_all(engine)
```

**Correct (a migration with `upgrade` and `downgrade`):**

```python
"""0005_orders"""
revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.create_table("orders", ...)


def downgrade() -> None:
    op.drop_table("orders")
```

## `data-price-snapshot`: Copy the unit price into the order line at checkout

**Impact:** HIGH. A later price change must not change an old order. `OrderLine.unit_price` holds the price that the shopper paid, and the order history reads it from there.

**Incorrect (the order shows the current price of the product):**

```python
OrderLineOut(product_id=l.product_id, name=name, unit_price=product.price, quantity=l.quantity)
```

**Correct (the stored unit price):**

```python
db.add(OrderLine(order_id=order.id, product_id=product_id, unit_price=price, quantity=quantity))
...
OrderLineOut(product_id=l.product_id, name=name, unit_price=l.unit_price, quantity=l.quantity)
```

## `data-seed-idempotent`: Write seed data with INSERT ... ON CONFLICT DO NOTHING

**Impact:** MEDIUM. `python -m app.seed` runs again on a database that already has data and must keep 20 products in 4 categories.

**Incorrect (a plain insert that fails or duplicates on the second run):**

```python
db.add(Product(name=name, description=description, category_id=ids[category], price=Decimal(price), stock=stock))
```

**Correct (a conflict on the unique name is skipped):**

```python
db.execute(
    insert(Product)
    .values(name=name, description=description, category_id=ids[category],
            price=Decimal(price), stock=stock)
    .on_conflict_do_nothing(index_elements=["name"])
)
```

## Reference

- FastAPI, async and def: https://fastapi.tiangolo.com/async/
- FastAPI, dependencies with yield: https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/
- FastAPI, dependencies (the Annotated form that the docs prefer): https://fastapi.tiangolo.com/tutorial/dependencies/
- SQLAlchemy 2.0, the legacy Query object: https://docs.sqlalchemy.org/en/20/orm/queryguide/query.html
- SQLAlchemy 2.0, UPDATE, DELETE and row count: https://docs.sqlalchemy.org/en/20/tutorial/data_update.html
- SQLAlchemy 2.0, Select.with_for_update: https://docs.sqlalchemy.org/en/20/core/selectable.html#sqlalchemy.sql.expression.Select.with_for_update
- SQLAlchemy 2.0, PostgreSQL ON CONFLICT: https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#insert-on-conflict-upsert
- SQLAlchemy 2.0, declarative tables with Mapped: https://docs.sqlalchemy.org/en/20/orm/declarative_tables.html
- Alembic, tutorial (the docs of the latest version, 1.15 has no versioned page): https://alembic.sqlalchemy.org/en/latest/tutorial.html

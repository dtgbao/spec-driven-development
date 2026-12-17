# Data access

Models, queries, transactions and migrations of the Postgres database.
Read [be error handling](backend/error-handling.md) for rollback, and [be testing](backend/testing-standards.md) for the test database.

Applies to: `backend/app/**/*.py`, `backend/alembic/versions/*.py`

| ID | Impact | Rule |
|---|---|---|
| `data-money-numeric` | CRITICAL | Store money as `Numeric(10, 2)` and compute with `Decimal`, never with a float |
| `data-conditional-stock-update` | CRITICAL | Lower stock with one `UPDATE ... WHERE stock >= quantity`, and refuse the line when no row matched |
| `data-statements-2-0` | HIGH | Query with `select()`, `update()` and `delete()` through `db.execute()` or `db.scalars()`, never `db.query()` |
| `data-check-constraints` | HIGH | Back each business limit with a `CheckConstraint` in the model and in its migration |
| `data-lock-session-row` | HIGH | Lock the guest session row with `with_for_update()` at the start of checkout |
| `data-session-per-request` | HIGH | Get the `Session` from `Depends(get_db)`, and never open `SessionLocal()` in a route |
| `data-migration-per-table` | HIGH | Add one numbered Alembic migration for each table change, with `upgrade()` and `downgrade()` |
| `data-price-snapshot` | HIGH | Copy the unit price into the order line when the order is made |
| `data-mapped-columns` | MEDIUM | Declare model columns with `Mapped[...]` and `mapped_column()`, not `Column()` |
| `data-idempotent-seed` | MEDIUM | Insert seed rows with `ON CONFLICT DO NOTHING`, so the seed can run twice |

## `data-money-numeric`: Store money as `Numeric(10, 2)` and compute with `Decimal`, never with a float (CRITICAL)

- A float column or a float sum gives cents errors, and an order total must be exact.

**Incorrect (a float column, a float sum):**

```python
price: Mapped[float]
total = 0.0
```

**Correct (`backend/app/models.py`, `backend/app/checkout.py`):**

```python
price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
total = Decimal("0")
```

## `data-conditional-stock-update`: Lower stock with one `UPDATE ... WHERE stock >= quantity`, and refuse the line when no row matched (CRITICAL)

- Two checkouts can both read the last units and both write. The stock then goes below zero.
- The `WHERE` clause makes the database decide. `rowcount` is the number of rows that matched.

**Incorrect (read, compare, write):**

```python
if product.stock >= quantity:
    product.stock -= quantity
```

**Correct (`backend/app/checkout.py`):**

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

## `data-statements-2-0`: Query with `select()`, `update()` and `delete()` through `db.execute()` or `db.scalars()`, never `db.query()` (HIGH)

- The SQLAlchemy 2.0 docs call `Query` a legacy construct.
- One style keeps each query readable in the same way.

**Incorrect (the legacy `Query`):**

```python
db.query(CartLine).filter(CartLine.session_id == session_id).delete()
```

**Correct (2.0 statements, as in `backend/app/cart.py`):**

```python
rows = db.execute(select(CartLine, Product).join(Product, CartLine.product_id == Product.id))
db.execute(delete(CartLine).where(CartLine.session_id == session_id))
```

## `data-check-constraints`: Back each business limit with a `CheckConstraint` in the model and in its migration (HIGH)

- A Python check misses a second writer or a race. The database refuses a bad row in every case.
- The model and the migration must carry the same constraint.

**Incorrect (a limit only in Python):**

```python
stock: Mapped[int]
```

**Correct (`backend/app/models.py`):**

```python
__table_args__ = (CheckConstraint("price > 0"), CheckConstraint("stock >= 0"))
```

## `data-lock-session-row`: Lock the guest session row with `with_for_update()` at the start of checkout (HIGH)

- A double submit makes two orders from one cart.
- With the lock, the second checkout waits, then sees an empty cart and gets a 409.

**Incorrect (no lock):**

```python
rows = db.execute(select(CartLine.quantity, Product).where(CartLine.session_id == session_id)).all()
```

**Correct (`backend/app/checkout.py`):**

```python
db.execute(select(GuestSession.id).where(GuestSession.id == session_id).with_for_update())
```

## `data-session-per-request`: Get the `Session` from `Depends(get_db)`, and never open `SessionLocal()` in a route (HIGH)

- `get_db` closes the session in `finally`. A session opened by hand is easy to leave open.
- Scripts such as `seed.py` are not routes. They open `SessionLocal()` in a `with` block.

**Incorrect (a session opened in the route):**

```python
db = SessionLocal()
product = db.get(Product, product_id)
```

**Correct (`backend/app/db.py`):**

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

## `data-migration-per-table`: Add one numbered Alembic migration for each table change, with `upgrade()` and `downgrade()` (HIGH)

- One migration for each table keeps a failure easy to find and to undo.
- Name the file `000N_<name>.py`, set `revision = "000N"`, and point `down_revision` at the one before.
- Change the model in the same change. Never edit a migration that ran.

**Incorrect (tables made from the models):**

```python
Base.metadata.create_all(engine)
```

**Correct (`backend/alembic/versions/0005_orders.py`):**

```python
revision = "0005"
down_revision = "0004"

def upgrade() -> None:
    op.create_table("orders", ...)
    op.create_index("ix_orders_session_id", "orders", ["session_id"])

def downgrade() -> None:
    op.drop_table("orders")
```

## `data-price-snapshot`: Copy the unit price into the order line when the order is made (HIGH)

- The product price changes later. An old order must still show what the guest paid.

**Incorrect (the order reads the live price):**

```python
OrderLineOut(unit_price=product.price, ...)
```

**Correct (`backend/app/checkout.py`):**

```python
db.add(OrderLine(order_id=order.id, product_id=product_id, unit_price=price, quantity=quantity))
```

## `data-mapped-columns`: Declare model columns with `Mapped[...]` and `mapped_column()`, not `Column()` (MEDIUM)

- The docs say `mapped_column()` supersedes `Column()` in declarative models.
- Migrations are not models. They use `sa.Column` with `op.create_table`.

**Incorrect (`Column` in a model):**

```python
id = Column(Integer, primary_key=True)
```

**Correct (`backend/app/models.py`):**

```python
id: Mapped[int] = mapped_column(primary_key=True)
name: Mapped[str] = mapped_column(String(50), unique=True)
```

## `data-idempotent-seed`: Insert seed rows with `ON CONFLICT DO NOTHING`, so the seed can run twice (MEDIUM)

- A plain insert fails on the second run of `python -m app.seed`.

**Incorrect (a plain insert):**

```python
db.add(Product(name=name, ...))
```

**Correct (`backend/app/seed.py`):**

```python
db.execute(
    insert(Product)
    .values(name=name, description=description, category_id=ids[category], price=Decimal(price), stock=stock)
    .on_conflict_do_nothing(index_elements=["name"])
)
```

## Reference

- SQLAlchemy 2.0, Legacy Query API: https://docs.sqlalchemy.org/en/20/orm/queryguide/query.html
- SQLAlchemy 2.0, Declarative table configuration: https://docs.sqlalchemy.org/en/20/orm/declarative_tables.html
- SQLAlchemy 2.0, ORM-enabled INSERT, UPDATE and DELETE: https://docs.sqlalchemy.org/en/20/orm/queryguide/dml.html
- SQLAlchemy 2.0, `CursorResult.rowcount`: https://docs.sqlalchemy.org/en/20/core/connections.html#sqlalchemy.engine.CursorResult.rowcount
- SQLAlchemy 2.0, `with_for_update`: https://docs.sqlalchemy.org/en/20/core/selectable.html#sqlalchemy.sql.expression.Select.with_for_update
- FastAPI, Dependencies with yield: https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/
- Alembic, Tutorial: https://alembic.sqlalchemy.org/en/latest/tutorial.html

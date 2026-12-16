# Data access

Models, queries, transactions, migrations and seed data on Postgres through SQLAlchemy 2.0. For the routes that call them read api-standards.md. For the database settings read configuration.md.

| ID | Impact | Rule |
|---|---|---|
| `data-stock-conditional-update` | CRITICAL | Lower stock with a conditional `UPDATE` and check the row count |
| `data-lock-session-row` | CRITICAL | Lock the guest session row at the start of checkout |
| `data-check-constraints` | HIGH | Keep each numeric invariant as a `CHECK` constraint, in the model and in the migration |
| `data-migration-per-table` | HIGH | Give each table change its own numbered Alembic migration |
| `data-sqlalchemy-2-style` | HIGH | Write queries with `select`, `update`, `delete` and `db.get`, not with `db.query` |
| `data-order-line-snapshot` | HIGH | Copy the unit price into the order line at checkout |
| `data-like-escape` | HIGH | Escape `%`, `_` and `\` in a search term before `ILIKE` |
| `data-session-per-request` | MEDIUM | Open one session for each request with `get_db`, and commit in the route |
| `data-seed-idempotent` | MEDIUM | Write seed data with `ON CONFLICT DO NOTHING` |

## `data-stock-conditional-update`: Lower stock with a conditional `UPDATE` and check the row count

**Impact:** CRITICAL. A read, then a write, lets two checkouts take the last units. Stock goes below 0, or the shop sells what it does not have.

**Evidence:** `backend/app/checkout.py:37-44`, `.specs/shop-core/design.md:13`, https://docs.sqlalchemy.org/en/20/tutorial/data_update.html

**Incorrect (read the stock, then write it):**

```python
product = db.get(Product, product_id)
if product.stock >= quantity:
    product.stock -= quantity
```

**Correct (one statement checks and lowers, and no row changed means no stock):**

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

The stock check in `add_line` and `set_quantity` only gives the shopper an early message. The checkout is the guard.

## `data-lock-session-row`: Lock the guest session row at the start of checkout

**Impact:** CRITICAL. A double submit runs two checkouts of one cart in parallel. With the lock, the second waits and then sees an empty cart.

**Evidence:** `backend/app/checkout.py:23`, `backend/tests/test_checkout.py:64-82`, `.specs/shop-core/design.md:14`, https://docs.sqlalchemy.org/en/20/core/selectable.html#sqlalchemy.sql.expression.GenerativeSelect.with_for_update

**Incorrect (the cart is read with no lock):**

```python
rows = db.execute(select(CartLine.quantity, Product).join(Product).where(CartLine.session_id == session_id)).all()
```

**Correct (the session row is locked with `FOR UPDATE` first):**

```python
db.execute(select(GuestSession.id).where(GuestSession.id == session_id).with_for_update())
rows = db.execute(...).all()
```

## `data-check-constraints`: Keep each numeric invariant as a `CHECK` constraint, in the model and in the migration

**Impact:** HIGH. Application checks have gaps. The database is the last guard for price above 0, stock of 0 or more and quantity of 1 or more.

**Evidence:** `backend/app/models.py:25`, `backend/app/models.py:40`, `backend/alembic/versions/0002_products.py:20-21`, `backend/tests/test_checkout.py:139-142`

**Incorrect (the rule lives only in the route):**

```python
class Product(Base):
    stock: Mapped[int]
```

**Correct (the model and the migration both state it, and a test proves it with SQL):**

```python
__table_args__ = (CheckConstraint("price > 0"), CheckConstraint("stock >= 0"))
```

```python
sa.CheckConstraint("stock >= 0"),
```

## `data-migration-per-table`: Give each table change its own numbered Alembic migration

**Impact:** HIGH. The migration files are the history of the schema. One change in one file can be read, tested and rolled back alone.

**Evidence:** `backend/alembic/versions/0005_orders.py:1-9`, `backend/alembic/versions/0004_cart_lines.py:1-9`, `.specs/shop-core/requirements.md:13`, https://alembic.sqlalchemy.org/en/latest/tutorial.html

**Incorrect (a change in an old migration, or two tables in one file):**

```python
# 0005_orders.py
op.create_table("orders", ...)
op.create_table("order_lines", ...)
```

**Correct (the file `NNNN_<table>.py`, revision `"NNNN"`, a `down_revision` that points to the last one, and a `downgrade()` that drops):**

```python
"""0005_orders"""
revision = "0005"
down_revision = "0004"

def upgrade() -> None:
    op.create_table("orders", ...)

def downgrade() -> None:
    op.drop_table("orders")
```

The migration lists its columns by hand with `nullable=False`. The test `conftest.py` runs `alembic upgrade head` on `shop_test`, so a broken migration fails the whole test run.

## `data-sqlalchemy-2-style`: Write queries with `select`, `update`, `delete` and `db.get`, not with `db.query`

**Impact:** HIGH. The SQLAlchemy docs call `Query` a legacy construct. Two query styles in one file make a reader check which one a call uses.

**Evidence:** `backend/app/checkout.py:56`, `backend/app/cart.py:36`, user, 2026-12-16, https://docs.sqlalchemy.org/en/20/orm/queryguide/query.html

**Incorrect (the legacy `Query` form, as `checkout.py` has it today):**

```python
db.query(CartLine).filter(CartLine.session_id == session_id).delete()
```

**Correct (the 2.0 form, which every other query in the backend uses):**

```python
db.execute(delete(CartLine).where(CartLine.session_id == session_id))
line = db.get(CartLine, (guest.id, product.id))
```

`checkout.py:56` is the one old call. Move it to this form when you change that function.

## `data-order-line-snapshot`: Copy the unit price into the order line at checkout

**Impact:** HIGH. If an order reads the live product price, a price change later rewrites what the shopper paid.

**Evidence:** `backend/app/models.py:57-64`, `backend/app/checkout.py:54-55`, `backend/app/orders.py:23-24`

**Incorrect (the order shows the current product price):**

```python
OrderLineOut(product_id=l.product_id, name=name, unit_price=product.price, quantity=l.quantity)
```

**Correct (the order line has its own `unit_price`, which the checkout wrote):**

```python
db.add(OrderLine(order_id=order.id, product_id=product_id, unit_price=price, quantity=quantity))
```

## `data-like-escape`: Escape `%`, `_` and `\` in a search term before `ILIKE`

**Impact:** HIGH. A search for `%` would match each product. The term must match as plain text.

**Evidence:** `backend/app/catalog.py:12-13`, `backend/app/catalog.py:31`, `.specs/shop-core/design.md:12`

**Incorrect (the term is a pattern):**

```python
stmt = stmt.where(Product.name.ilike(f"%{q}%"))
```

**Correct (the helper escapes, and `escape` names the character):**

```python
stmt = stmt.where(Product.name.ilike(f"%{escape_like(q)}%", escape="\\"))
```

## `data-session-per-request`: Open one session for each request with `get_db`, and commit in the route

**Impact:** MEDIUM. A session that is not closed holds a connection. The route decides when a write is final, because checkout must roll back as a whole.

**Evidence:** `backend/app/db.py:9`, `backend/app/db.py:16-21`, https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/, https://docs.sqlalchemy.org/en/20/orm/session_basics.html

**Incorrect (a module-level session shared by all requests):**

```python
db = SessionLocal()

@router.get("/cart")
def get_cart():
    return cart_out(db, ...)
```

**Correct (the dependency yields a session and closes it, with `autoflush=False` set on the factory):**

```python
SessionLocal = sessionmaker(bind=engine, autoflush=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

## `data-seed-idempotent`: Write seed data with `ON CONFLICT DO NOTHING`

**Impact:** MEDIUM. The seed command runs again on a database that has data. A plain insert fails on the unique names or doubles the catalog.

**Evidence:** `backend/app/seed.py:43`, `backend/app/seed.py:51`, `backend/tests/test_seed.py:32-36`, https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#insert-on-conflict-upsert

**Incorrect (a plain insert):**

```python
db.add(Product(name=name, description=description, category_id=ids[category], price=Decimal(price), stock=stock))
```

**Correct (the PostgreSQL `insert` skips a row that exists):**

```python
from sqlalchemy.dialects.postgresql import insert

db.execute(insert(Product).values(...).on_conflict_do_nothing(index_elements=["name"]))
```

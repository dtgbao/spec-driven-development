# Data access

SQLAlchemy models, Alembic migrations, queries and the checkout transaction. Rollback on error is in `error-handling.md`.

| ID | Impact | Rule |
|---|---|---|
| `data-conditional-stock-update` | CRITICAL | Lower stock with `UPDATE ... WHERE stock >= quantity`. Check `rowcount`. Never read the stock and then write it. |
| `data-lock-session-row` | CRITICAL | Lock the guest session row with `FOR UPDATE` at the start of checkout. |
| `data-numeric-money` | HIGH | Store money as `Numeric(10, 2)`. Use `Decimal` in Python. Never use `float`. |
| `data-constraints-in-db` | HIGH | Put each invariant in a `CheckConstraint` in the model and in its migration. |
| `data-snapshot-unit-price` | HIGH | Copy the product price into `order_lines.unit_price` when you place the order. |
| `data-migration-per-table` | HIGH | Write one hand-made migration for each table. Name it `NNNN_<table>`. Keep it equal to the model. |
| `data-select-style` | MEDIUM | Query with `select()` and `db.execute` or `db.scalars`. Do not use `db.query`. |
| `data-idempotent-seed` | MEDIUM | Make `seed` safe to run again with `ON CONFLICT DO NOTHING`. |

## `data-conditional-stock-update`: Lower stock with `UPDATE ... WHERE stock >= quantity`. Check `rowcount`. Never read the stock and then write it.

**Impact:** CRITICAL. A read, a check and a write leave a gap. Two checkouts both pass the check and stock goes below zero.
**Evidence:** `backend/app/checkout.py:36-44`, `backend/tests/test_checkout.py`

**Incorrect (read, check, write):**

```python
product = db.get(Product, product_id)
if product.stock < quantity:
    raise HTTPException(409, f"not enough stock: {product.name}")
product.stock -= quantity
```

**Correct (one statement, check the row count):**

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

## `data-lock-session-row`: Lock the guest session row with `FOR UPDATE` at the start of checkout.

**Impact:** CRITICAL. A double submit runs two checkouts for one cart. The lock makes the second wait. It then sees an empty cart.
**Evidence:** `backend/app/checkout.py:23`, `.specs/shop-core/design.md:17`

**Incorrect (no lock):**

```python
rows = db.execute(select(CartLine.quantity, Product)...).all()
```

**Correct (lock first, then read):**

```python
db.execute(select(GuestSession.id).where(GuestSession.id == session_id).with_for_update())
rows = db.execute(select(CartLine.quantity, Product)...).all()
```

## `data-numeric-money`: Store money as `Numeric(10, 2)`. Use `Decimal` in Python. Never use `float`.

**Impact:** HIGH. A float column or a float sum loses cents.
**Evidence:** `backend/app/models.py:22`, `backend/app/models.py:57`, `backend/app/checkout.py:34-46`

**Incorrect (float):**

```python
price: Mapped[float]
total = 0.0
```

**Correct (`Numeric` column, `Decimal` sum):**

```python
price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
total = Decimal("0")
total += price * quantity
```

## `data-constraints-in-db`: Put each invariant in a `CheckConstraint` in the model and in its migration.

**Impact:** HIGH. Code checks can be skipped by a new route or a script. A constraint cannot.
**Evidence:** `backend/app/models.py:25`, `backend/app/models.py:40`, `backend/alembic/versions/0004_cart_lines.py:19`, `backend/tests/test_checkout.py`

**Incorrect (check in route code only):**

```python
if quantity < 1:
    raise HTTPException(422, "bad quantity")
```

**Correct (constraint in the model and in the migration):**

```python
__table_args__ = (CheckConstraint("price > 0"), CheckConstraint("stock >= 0"))
```

```python
sa.CheckConstraint("quantity >= 1"),
```

## `data-snapshot-unit-price`: Copy the product price into `order_lines.unit_price` when you place the order.

**Impact:** HIGH. If an order line reads the live product price, a price change rewrites old orders.
**Evidence:** `backend/app/models.py:57`, `backend/app/checkout.py:54-55`

**Incorrect (order line has no price):**

```python
db.add(OrderLine(order_id=order.id, product_id=product_id, quantity=quantity))
```

**Correct (price at the time of sale):**

```python
db.add(OrderLine(order_id=order.id, product_id=product_id, unit_price=price, quantity=quantity))
```

## `data-migration-per-table`: Write one hand-made migration for each table. Name it `NNNN_<table>`. Keep it equal to the model.

**Impact:** HIGH. The model and the migration are two copies of the schema. The tests run `alembic upgrade head`, so a drift fails there.
**Evidence:** `backend/alembic/versions/0004_cart_lines.py:1-22`, `backend/alembic/versions/0005_orders.py:1-30`, `backend/tests/conftest.py:26-30`

**Incorrect (one migration for many tables, no downgrade):**

```python
def upgrade() -> None:
    op.create_table("orders", ...)
    op.create_table("order_lines", ...)
```

**Correct (one table, `downgrade` drops it):**

```python
"""0004_cart_lines"""
revision = "0004"
down_revision = "0003"

def upgrade() -> None:
    op.create_table("cart_lines", ...)

def downgrade() -> None:
    op.drop_table("cart_lines")
```

## `data-select-style`: Query with `select()` and `db.execute` or `db.scalars`. Do not use `db.query`.

**Impact:** MEDIUM. The repository pins SQLAlchemy 2.0 and uses `select()` and `Mapped[]` everywhere except one line. Mixed styles confuse readers.
**Evidence:** `backend/app/cart.py:10-16`, `backend/app/orders.py:15-18`, `backend/app/checkout.py:56` (old form)

**Incorrect (legacy `Query`):**

```python
db.query(CartLine).filter(CartLine.session_id == session_id).delete()
```

**Correct (2.0 style):**

```python
db.execute(delete(CartLine).where(CartLine.session_id == session_id))
```

## `data-idempotent-seed`: Make `seed` safe to run again with `ON CONFLICT DO NOTHING`.

**Impact:** MEDIUM. The README tells people to run `python -m app.seed`. A second run must not fail or add copies.
**Evidence:** `backend/app/seed.py`, `README.md:17-22`

**Incorrect (plain insert):**

```python
db.add(Product(name=name, ...))
```

**Correct (conflict on the unique name does nothing):**

```python
db.execute(
    insert(Product).values(name=name, ...).on_conflict_do_nothing(index_elements=["name"])
)
```

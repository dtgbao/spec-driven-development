# Task 3: Store the shop tables in Postgres

Spec: .specs/shop-core
Kind: setup

- 3.1 Add the six models to `models.py`
- 3.2 Add one migration for each table, `0001_categories` to `0006_order_lines`
- 3.3 Add the `CHECK` constraints on price, stock and quantity
**Acceptance:** the migrations chain from `0001` to `0006` and give the SQL of each table.
- _Kind: setup_
- _Design: Data Models_
- _Files: backend/app/models.py, backend/alembic/versions/0001_categories.py, backend/alembic/versions/0002_products.py, backend/alembic/versions/0003_guest_sessions.py, backend/alembic/versions/0004_cart_lines.py, backend/alembic/versions/0005_orders.py, backend/alembic/versions/0006_order_lines.py_
- _Verify: `cd backend && .venv/bin/python -c 'import app.models' && .venv/bin/alembic upgrade head --sql > /dev/null`_

## Commands

- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 3`

## Design: Data Models

The models go in `backend/app/models.py`. Each model has its own migration, given in the comment.

```python
class Category(Base):                                   # 0001_categories
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)

class Product(Base):                                    # 0002_products
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str] = mapped_column(Text)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    stock: Mapped[int]
    __table_args__ = (CheckConstraint("price > 0"), CheckConstraint("stock >= 0"))

class GuestSession(Base):                               # 0003_guest_sessions
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class CartLine(Base):                                   # 0004_cart_lines
    session_id: Mapped[str] = mapped_column(ForeignKey("guest_sessions.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    quantity: Mapped[int]
    __table_args__ = (CheckConstraint("quantity >= 1"),)

class Order(Base):                                      # 0005_orders
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("guest_sessions.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    full_name: Mapped[str]; street: Mapped[str]; city: Mapped[str]; postal_code: Mapped[str]; country: Mapped[str]
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))

class OrderLine(Base):                                  # 0006_order_lines
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    quantity: Mapped[int]
```

Address columns are `String(100)`. `Product`, `CartLine`, `Order` and `OrderLine` have relationships to the rows that their foreign keys name.

## Full test commands

None yet. The last task runs the suites that the tasks create.

`spec.py` runs `docker compose up -d --wait db` before each verify command. Do not run it in the verify command.

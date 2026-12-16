# Task 6: Seed the catalog

Spec: .specs/shop-core
Kind: behavior

_Requirements: 1.2, 17.1, 17.2, 17.3_
- 6.1 Write failing tests (TC-54, TC-55, TC-56, TC-58)
- 6.2 Add `seed(db)` with 4 categories and 20 products
- 6.3 Insert with `ON CONFLICT (name) DO NOTHING`
- 6.4 Run `seed` from `python -m app.seed` on `DATABASE_URL`
**Acceptance:** two seed runs leave 20 products in 4 categories.
- _Design: seed(db: Session) -> None; Data Models; TC-54; TC-55; TC-56; TC-58_
- _Files: backend/tests/test_seed.py, backend/app/seed.py_
- _Verify: `cd backend && .venv/bin/pytest tests/test_seed.py`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 6`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 6`

## Criteria

- 1.2 THE catalog page SHALL show all products on one page.
- 17.1 WHEN the seed command runs on an empty database, THE database SHALL hold 20 products in 4 categories.
- 17.2 THE seed command SHALL give each product a name, a description, a price more than 0.00 and a stock of 0 or more.
- 17.3 WHEN the seed command runs a second time, THE database SHALL still hold 20 products in 4 categories.

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-54 | S2 | Seed empty tables | 20 products in 4 categories | 17.1 |
| TC-55 | S2 | Seed empty tables | each product has a name, a description, a price above 0.00 and stock 0 or more | 17.2 |
| TC-56 | S2 | Seed empty tables two times | 20 products in 4 categories | 17.3 |
| TC-58 | S1 | Seed empty tables, then list the products | 20 products in one response | 1.2 |

- **S2** (medium): `seed(db)` and the models on `shop_test`. Catches: seed counts, repeat runs, constraints. Misses: HTTP.
- **S1** (medium): the FastAPI app through `TestClient` on `shop_test`. Catches: SQL, status codes, cookies, transactions, rollback. Misses: frontend rendering.

## Test setup

Backend tests go in `backend/tests/` and run with `pytest`. Frontend tests go in `frontend/tests/` and run with `npx vitest run`.

**Shared setup:**

- Backend: `conftest.py` sets `DATABASE_URL` to `shop_test`, runs `alembic upgrade head` once, and truncates all tables before each test
- Backend fixture catalog: the table below, in each S1 case that does not name empty tables
- Session A and session B are two `TestClient` objects, each with its own cookie jar
- Address Ada: "Ada Lovelace", "1 Main St", "Springfield", "12345", "US"
- Frontend: `tests/fixtures.ts` holds the same three products and address Ada
- E2E `globalSetup`: migrate `shop_test`, truncate it with `RESTART IDENTITY`, run `python -m app.seed`
- E2E `webServer`: uvicorn on `shop_test` and `npm run dev`, with `docker compose up -d` before the run

| ID | Product | Category | Price | Stock |
|----|---------|----------|-------|-------|
| 1 | Coffee Mug | Kitchen | 12.50 | 5 |
| 2 | Tea Pot | Kitchen | 22.49 | 2 |
| 3 | Water Jug | Kitchen | 9.00 | 0 |

## Design: `seed(db: Session) -> None`

It goes in `backend/app/seed.py`, and `python -m app.seed` runs it on `DATABASE_URL`. It inserts 4 categories and 20 products with `INSERT … ON CONFLICT (name) DO NOTHING`.

- Categories: Kitchen, Books, Stationery, Garden, with 5 products each
- Kitchen holds "Coffee Mug" at 12.50 with stock 10
- One product has stock 0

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

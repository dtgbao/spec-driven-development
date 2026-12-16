# Design Document: shop-core

## Overview

The design adds a FastAPI backend on Postgres and a Next.js frontend to an empty repository. Postgres owns the catalog, the carts, the guest sessions and the orders. The frontend keeps the price and cart logic in `frontend/lib/` and reaches the backend through a Next.js rewrite.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Browser to backend | Next.js rewrite of `/api/*` to FastAPI | One origin for the browser: first-party cookie, no CORS |
| Search | Backend `ILIKE` on `name`, with `%`, `_` and `\` escaped | The term matches as plain text |
| Stock guard | `UPDATE … WHERE stock >= quantity`, plus `CHECK (stock >= 0)` | Two checkouts cannot both take the last units |
| Double submit | Lock the guest session row at checkout | A second checkout waits, then sees an empty cart |
| Money in the frontend | Integer cents, parsed from the decimal string | No float error: 0.10 plus 0.20 is 30 cents |
| Owner of each total | Frontend: line subtotal and cart total. Backend: order total | Each number has one owner |
| Session cookie | `session_id`, `secrets.token_urlsafe(32)`, HttpOnly, SameSite=Lax, no Max-Age | 256 random bits |
| Test database | `shop_test` in the same container, truncated before each test | Locks, constraints and threads need real commits |
| Page tests | Testing Library components in jsdom | Page criteria get a small seam with no browser |
| End-to-end tests | Optional Playwright suite in `frontend/e2e/`, on `shop_test`, truncated and seeded before the run | Each run starts with the same stock and order IDs |

---

## Architecture

The change creates three parts: Postgres in Docker, the backend in `backend/` and the frontend in `frontend/`.

```mermaid
flowchart LR
    B[Browser] -->|pages| N[Next.js :3000]
    B -->|fetch /api/*| N
    N -->|server components, BACKEND_URL| F[FastAPI :8000]
    N -->|rewrite /api/* with cookie| F
    F --> P[(Postgres :5432 in Docker)]
```

The catalog and product pages are server components: they need no session. The cart, checkout and order pages are client components: the browser sends the cookie to `/api`.

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Database | `docker-compose.yml` | New. Service `db`, image `postgres:17.4`, user, password and database `shop` |
| Test database | `db/init/create-test-db.sql` | New. `CREATE DATABASE shop_test`, mounted in `/docker-entrypoint-initdb.d` |
| Migrations | `backend/alembic.ini`, `backend/alembic/env.py` | New. Read `DATABASE_URL` |
| Migrations | `backend/alembic/versions/0001_…` to `0006_…` | New. One table each |
| Backend app | `backend/app/main.py`, `db.py`, `models.py`, `schemas.py` | New |
| Guest session | `backend/app/session.py` | New. Dependency `guest_session` |
| Routes | `backend/app/catalog.py`, `cart.py`, `checkout.py`, `orders.py` | New |
| Fake payment | `backend/app/payment.py` | New. `charge` |
| Seed | `backend/app/seed.py` | New. `python -m app.seed` |
| Backend config | `backend/requirements.txt`, `backend/pytest.ini` | New. Pinned versions, `pythonpath = .` |
| Backend tests | `backend/tests/` | New |
| Frontend config | `frontend/package.json`, `next.config.ts`, `vitest.config.ts` | New |
| Frontend logic | `frontend/lib/` | New. Money, cart, address, API client, types |
| Frontend pages | `frontend/app/`, `frontend/components/` | New |
| Frontend tests | `frontend/tests/` | New. `vitest.config.ts` excludes `e2e/` |
| E2E tests | `frontend/playwright.config.ts`, `frontend/e2e/` | New. Optional. `npx playwright test` |
| README | `README.md` | New |

### Pinned Versions

Each dependency has an exact version: `==` in `requirements.txt`, no `^` or `~` in `package.json`.

| Part | Versions |
|------|----------|
| Runtime | Python 3.12, Node 22, `postgres:17.4` |
| Backend | fastapi 0.115.12, uvicorn 0.34.2, sqlalchemy 2.0.40, psycopg[binary] 3.2.6, alembic 1.15.2, pydantic 2.11.3 |
| Backend tests | pytest 8.3.5, httpx 0.28.1 |
| Frontend | next 15.3.1, react 19.1.0, react-dom 19.1.0, typescript 5.8.3 |
| Styles | tailwindcss 4.1.4, @tailwindcss/postcss 4.1.4, shadcn 2.5.0 (Button, Input, Card) |
| Frontend tests | vitest 3.1.2, @vitejs/plugin-react 4.4.1, jsdom 26.1.0, @testing-library/react 16.3.0, @testing-library/dom 10.4.0 |
| E2E tests | @playwright/test 1.52.0, Chromium only |

Packages that shadcn adds also get exact versions.

### Alternatives Considered

#### Shape A: Next.js proxy (selected)

```ts
// next.config.ts
rewrites: async () => [{ source: "/api/:path*", destination: "http://localhost:8000/:path*" }]
// browser: fetch("/api/cart")                  -> cookie of localhost:3000
// server:  fetch(`${BACKEND_URL}/products`)    -> no cookie needed
```

#### Shape B: Browser calls FastAPI directly

```python
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
```

```ts
fetch("http://localhost:8000/cart", { credentials: "include" })
```

**Reason:** Shape B adds CORS with credentials and puts a second origin in the browser. Shape A keeps one origin and no CORS code.

---

## Components and Interfaces

### HTTP API

The backend has eight routes. Each session route uses the dependency `guest_session`.

| Method and path | Body | Success | Errors |
|-----------------|------|---------|--------|
| `GET /products?q=` | — | 200 `list[ProductOut]`, ordered by `id` | — |
| `GET /products/{id}` | — | 200 `ProductOut` | 404 |
| `GET /cart` | — | 200 `CartOut` | — |
| `POST /cart/lines` | `AddLine` | 200 `CartOut` | 404, 409 |
| `PATCH /cart/lines/{product_id}` | `SetQuantity` | 200 `CartOut` | 404, 409, 422 |
| `DELETE /cart/lines/{product_id}` | — | 200 `CartOut` | 404 |
| `POST /checkout` | `ShippingAddress` | 201 `OrderOut` | 409, 422 |
| `GET /orders` | — | 200 `list[OrderOut]`, `created_at` then `id`, newest first | — |

### Schemas (`backend/app/schemas.py`)

Pydantic sends each `Money` value as a string with two decimals.

```python
Money = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]
Field100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

class ProductOut(BaseModel):   id: int; name: str; description: str; category: str; price: Money; stock: int
class CartLineOut(BaseModel):  product_id: int; name: str; unit_price: Money; quantity: int; stock: int
class CartOut(BaseModel):      lines: list[CartLineOut]
class AddLine(BaseModel):      product_id: int
class SetQuantity(BaseModel):  quantity: int = Field(ge=1)          # 2.5 and 0 give 422
class ShippingAddress(BaseModel):
    full_name: Field100; street: Field100; city: Field100; postal_code: Field100; country: Field100
class OrderLineOut(BaseModel): product_id: int; name: str; unit_price: Money; quantity: int
class OrderOut(ShippingAddress): id: int; created_at: datetime; lines: list[OrderLineOut]; total: Money
```

### `guest_session(request: Request, response: Response, db: Session = Depends(get_db)) -> GuestSession`

It goes in `backend/app/session.py`. It returns the known session, or it makes a new one and sets the cookie.

```python
sid = request.cookies.get("session_id")
guest = db.get(GuestSession, sid) if sid else None
if guest is None:
    guest = GuestSession(id=secrets.token_urlsafe(32))
    db.add(guest)
    db.commit()
    response.set_cookie("session_id", guest.id, httponly=True, samesite="lax")
return guest
```

### Cart Routes (`backend/app/cart.py`)

Each route reads the product and the line of the guest session, writes, commits and returns `CartOut`.

| Route | New quantity | 409 when |
|-------|--------------|----------|
| Add | old quantity + 1, or 1 for a new line | new quantity > `product.stock` |
| Set | `body.quantity` | new quantity > `product.stock` |
| Remove | line deleted | — |

### `charge(amount: Decimal) -> bool`

It goes in `backend/app/payment.py`. It is the fake payment: it calls no service and returns `True`.

### `seed(db: Session) -> None`

It goes in `backend/app/seed.py`, and `python -m app.seed` runs it on `DATABASE_URL`. It inserts 4 categories and 20 products with `INSERT … ON CONFLICT (name) DO NOTHING`.

- Categories: Kitchen, Books, Stationery, Garden, with 5 products each
- Kitchen holds "Coffee Mug" at 12.50 with stock 10
- One product has stock 0

### Frontend Logic (`frontend/lib/`)

The money and cart functions use integer cents. Each money value from the backend is a string.

```ts
// lib/money.ts
export function toCents(amount: string): number {              // "44.98" -> 4498
  const [whole, frac = ""] = amount.split(".");
  return Number(whole) * 100 + Number(frac.padEnd(2, "0"));
}
export function formatUsd(cents: number): string {             // 4498 -> "$44.98"
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(cents / 100);
}
// lib/cart.ts
export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
export const cartTotal = (lines: CartLine[]) => lines.reduce((sum, l) => sum + lineSubtotal(l), 0);
// lib/address.ts: each field that is empty after trim gets "Required"
export function addressErrors(a: ShippingAddress): Partial<Record<keyof ShippingAddress, "Required">>
// lib/api.ts: base URL is BACKEND_URL on the server, "/api" in the browser
export async function api<T>(path: string, init?: RequestInit): Promise<T>   // throws ApiError(status, detail)
export async function getProduct(id: string): Promise<Product | null>        // null on 404 or 422
```

`lib/types.ts` has `Product`, `CartLine`, `Cart`, `ShippingAddress`, `Order`, with the snake_case keys of the schemas.

### Frontend Components

Each page fetches data and passes it to one component in `frontend/components/`.

| Route | Kind | Component and props | Text |
|-------|------|---------------------|------|
| `/?q=` | Server | `ProductList({ products })`, `SearchForm` (GET form, field `q`) | Name, category, price, "Out of stock", "No products found" |
| `/products/[id]` | Server | `ProductDetail({ product })` | All fields, "In stock: 5" or "Out of stock" |
| `/products/[id]` | Client | `AddToCartButton({ productId, stock })` | "Add to cart", disabled at stock 0. "Added to cart" or backend detail |
| `/products/[id]` | `not-found.tsx` | `notFound()` when `getProduct` gives null | "Product not found" |
| `/cart` | Client | `CartView({ cart, onQuantity, onRemove })` | Lines, "Total: $57.48", "Checkout" link, "Your cart is empty" |
| `/checkout` | Client | `CheckoutForm({ onSubmit })`, `OrderConfirmation({ order })` | "Required", "Order #7 confirmed. Total: $25.00" |
| `/orders` | Client | `OrderList({ orders })` | "Order #7", UTC date, "Coffee Mug × 2", total, "No orders yet" |

The checkout page shows the backend `detail` of a 409 or 422 above the form.

---

## Checkout

### Placing an Order

`POST /checkout` makes the order in one transaction:

1. Lock the guest session row with `SELECT … FOR UPDATE`
2. Read the cart lines, ordered by `product_id`
3. If there is no line, refuse with 409 "cart is empty"
4. For each line, lower the stock with `UPDATE products SET stock = stock - quantity WHERE id = … AND stock >= quantity`
   - If no row changes, roll back and refuse with 409 "not enough stock: {name}"
5. Add the line subtotals as `Decimal` to get the order total
6. Call `charge(total)`. If it returns `False`, roll back and refuse with 402 "payment failed"
7. Insert the order and its lines, with the unit price of each product
8. Delete the cart lines
9. Commit and return 201 with `OrderOut`

The rollback in step 4 also undoes the stock of earlier lines.

---

## Data Models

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

---

## Error Handling

The backend sends each error as FastAPI `{"detail": …}`.

| Condition | Guard | Status and message |
|-----------|-------|--------------------|
| Product ID unknown | `db.get(Product, id) is None` | 404 `"product not found: {id}"` |
| Line not in the cart | no `CartLine` for the session and product | 404 `"line not in cart: {product_id}"` |
| Quantity below 1 or not whole | `SetQuantity` | 422, Pydantic detail |
| Add or set above stock | new quantity > `product.stock` | 409 `"not enough stock: {name}"` |
| Address field empty or spaces | `Field100` | 422, `loc` names the field |
| Cart empty at checkout | no cart line | 409 `"cart is empty"` |
| Stock short at checkout | conditional `UPDATE` changes no row | 409 `"not enough stock: {name}"` |
| Payment refused | `charge(total)` is `False` | 402 `"payment failed"` |
| Form field empty | `addressErrors` | "Required" below the field, no submit |

---

## Testing Strategy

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

### Seams

- **S1** (medium): the FastAPI app through `TestClient` on `shop_test`. Catches: SQL, status codes, cookies, transactions, rollback. Misses: frontend rendering.
- **S2** (medium): `seed(db)` and the models on `shop_test`. Catches: seed counts, repeat runs, constraints. Misses: HTTP.
- **S3** (small): the functions in `frontend/lib/`. Catches: cents, totals, format, address checks. Misses: rendering.
- **S4** (small): components in `frontend/components/` rendered in jsdom with Testing Library. Catches: page text and disabled buttons. Misses: the Next.js rewrite and the 404 status of `notFound()`.
- **S5** (small): the text of `README.md`, read by `backend/tests/test_readme.py`. Catches: missing or misordered commands. Misses: commands that fail.
- **S6** (large): the full app in headless Chromium. Framework: Playwright. Catches: broken wiring, such as the rewrite and the cookie. Misses: the rules that S1 tests. Optional.

### Unit Tests

Test the price logic through `frontend/lib/` (S3):

- **TC-1**: Format the amount "44.98" → "$44.98" (11.2)
- **TC-2**: Cart total of two lines, 0.10 × 1 and 0.20 × 1 → "$0.30" (11.3)
- **TC-3**: Line subtotal of Tea Pot × 2 → "$44.98" (10.1)
- **TC-4**: Cart total of Coffee Mug × 1 and Tea Pot × 2 → "$57.48" (10.2)
- **TC-5**: Address Ada with street "   " → only street has "Required" (13.2)

Test one component at a time in jsdom (S4):

- **TC-6**: Render the product list with Coffee Mug → its row shows "Coffee Mug", "Kitchen" and "$12.50" (1.1)
- **TC-7**: Render the product list with no product → "No products found" (2.4)
- **TC-8**: Render the product list with Water Jug → its row shows "Out of stock" (4.1)
- **TC-9**: Render the product detail of Coffee Mug → its description, "Kitchen", "$12.50" and "In stock: 5" (3.1)
- **TC-10**: Render the product detail of Water Jug → "Out of stock" (4.1)
- **TC-11**: Render the product detail of Water Jug → the "Add to cart" button is disabled (4.2)
- **TC-12**: Render the not-found page of a product → "Product not found" (3.2)
- **TC-13**: Render the cart view with Tea Pot × 2 → its row shows "Tea Pot", "$22.49", quantity 2 and "$44.98" (10.1)
- **TC-14**: Render the cart view with Coffee Mug × 1 and Tea Pot × 2 → "Total: $57.48" (10.2)
- **TC-15**: Render the cart view with no line → "Your cart is empty" (10.3)
- **TC-16**: Render the cart view with no line → no "Checkout" link (10.3)
- **TC-17**: Submit the checkout form with an empty street → "Required" below Street (13.2)
- **TC-18**: Submit the checkout form with an empty street → the submit handler is not called (13.2)
- **TC-19**: Render the confirmation of order 7 with total 25.00 → "Order #7 confirmed. Total: $25.00" (12.4)
- **TC-20**: Render the order list with order 7, 2026-12-15T10:00:00Z, Coffee Mug × 2, total 25.00 → "Order #7", "2026-12-15", "Coffee Mug × 2", "$25.00" (16.2)
- **TC-21**: Render the order list with no order → "No orders yet" (16.3)
- **TC-22**: Render the order list with orders 8 and 7 in that order → "Order #8" comes before "Order #7" (16.1)

Test one request at a time through the API (S1):

- **TC-23**: Search for "ug" → Coffee Mug and Water Jug, not Tea Pot (2.1)
- **TC-24**: Search for "MUG" → the list holds Coffee Mug (2.2)
- **TC-25**: Search for an empty term → all 3 products (2.3)
- **TC-26**: Search for "zzz" → an empty list (2.4)
- **TC-27**: Get product 1 → name Coffee Mug, its description, category "Kitchen", price "12.50", stock 5 (3.1)
- **TC-28**: Get product 9999 → 404 "product not found: 9999" (3.2)
- **TC-29**: Get product 3 → price "9.00" (11.1)
- **TC-30**: Get the cart with no cookie → a `session_id` cookie with HttpOnly (5.1)
- **TC-31**: Get the cart with no cookie → the session ID has 43 characters, which is 256 bits (5.1)
- **TC-32**: Get the cart with cookie "unknown" → a new `session_id` cookie that is not "unknown" (5.3)
- **TC-33**: Get the cart with cookie "unknown" → no line (5.3)
- **TC-34**: Add Coffee Mug to an empty cart → one line, Coffee Mug, quantity 1 (6.1)
- **TC-35**: Add Coffee Mug two times → quantity 2 (6.2)
- **TC-36**: Add product 9999 → 404 "product not found: 9999" (6.3)
- **TC-37**: Add Water Jug → 409 "not enough stock: Water Jug" (8.1)
- **TC-38**: Add Water Jug → the cart has no line (8.1)
- **TC-39**: Set Coffee Mug from 1 to 3 → quantity 3 (7.1)
- **TC-40**: Set Coffee Mug from 1 to 0 → 422 (7.2)
- **TC-41**: Set Coffee Mug from 1 to 0 → quantity stays 1 (7.2)
- **TC-42**: Set Coffee Mug from 1 to 2.5 → 422 (7.2)
- **TC-43**: Set Coffee Mug from 1 to 6 → 409 "not enough stock: Coffee Mug" (8.3)
- **TC-44**: Set Coffee Mug from 1 to 6 → quantity stays 1 (8.3)
- **TC-45**: Add Tea Pot three times → the third add gives 409 "not enough stock: Tea Pot" (8.2)
- **TC-46**: Add Tea Pot three times → quantity stays 2 (8.2)
- **TC-47**: Remove Coffee Mug from a cart with Coffee Mug × 1 → no line (9.1)
- **TC-48**: Remove Tea Pot from a cart with only Coffee Mug → 404 "line not in cart: 2" (9.2)
- **TC-49**: Check out Coffee Mug × 2 with address Ada → 201, total "25.00", one line Coffee Mug × 2 at "12.50" (12.1)
- **TC-50**: Check out Coffee Mug × 2 → Coffee Mug has stock 3 (12.2)
- **TC-51**: Check out Coffee Mug × 2 → the cart has no line (12.3)
- **TC-52**: Check out Coffee Mug × 1 with city "   " → 422, and the error `loc` names "city" (13.1)
- **TC-53**: Check out with a new session → 409 "cart is empty" (15.1)

Test the seed on the test database (S2):

- **TC-54**: Seed empty tables → 20 products in 4 categories (17.1)
- **TC-55**: Seed empty tables → each product has a name, a description, a price above 0.00 and stock 0 or more (17.2)
- **TC-56**: Seed empty tables two times → 20 products in 4 categories (17.3)

Test the README text (S5):

- **TC-57**: Read `README.md` → in order: `docker compose up -d`, `alembic upgrade head`, `python -m app.seed`, `uvicorn app.main:app`, `npm run dev`, `pytest`, `npx vitest run` (18.1)

### Integration Tests

Test a flow of many requests through the API (S1):

- **TC-58**: Seed empty tables, then list the products → 20 products in one response (1.2)
- **TC-59**: Session A adds Coffee Mug, then gets the cart → one line, Coffee Mug × 1 (5.2)
- **TC-60**: Session A adds Coffee Mug, then session B gets the cart → no line (5.4)
- **TC-61**: Session A checks out Coffee Mug × 1, then session B gets the orders → an empty list (5.4)
- **TC-62**: Session A checks out Coffee Mug, then Tea Pot, then gets the orders → the Tea Pot order comes first (16.1)
- **TC-63**: Session A checks out Coffee Mug × 1, then checks out again → 409 "cart is empty" (15.1)
- **TC-64**: Session A checks out Coffee Mug × 1 two times → the orders hold 1 order (15.1)
- **TC-65**: A holds Coffee Mug × 1 and Tea Pot × 2. B buys Tea Pot × 1. A checks out → 409 "not enough stock: Tea Pot" (14.1)
- **TC-66**: The TC-65 flow → Coffee Mug still has stock 5 (14.2)
- **TC-67**: The TC-65 flow → the cart of A still holds Coffee Mug × 1 and Tea Pot × 2 (14.2)
- **TC-68**: The TC-65 flow → the orders of A are an empty list (14.2)
- **TC-69**: A and B each hold Tea Pot × 2 and check out in two threads at one time → one 201 and one 409 (14.3)
- **TC-70**: The TC-69 flow → Tea Pot has stock 0 (14.3)

### Edge Cases

Test the boundaries through the API (S1):

- **TC-71**: Search for "%" → an empty list (2.1)
- **TC-72**: Set Coffee Mug from 1 to 5, its stock → quantity 5 (7.1)
- **TC-73**: Check out Tea Pot × 2, its stock → 201, and Tea Pot has stock 0 (14.1)

Test the stock constraint on the test database (S2):

- **TC-74**: Set the stock of Coffee Mug to -1 with SQL → `IntegrityError` (14.3)

Test the button boundary in jsdom (S4):

- **TC-75**: Render the product detail of Coffee Mug → the "Add to cart" button is enabled (4.2)

### End-to-End Tests

Test the critical flow in the browser on the seeded catalog (S6). The cases run in order in one browser context:

- **TC-76**: Search for "mug" on the catalog page → the list shows "Coffee Mug" and "$12.50" (2.1, 1.1)
- **TC-77**: Open Coffee Mug and click "Add to cart" → "Added to cart" (6.1)
- **TC-78**: Open the cart page → "Total: $12.50" (10.2)
- **TC-79**: Check out with address Ada → "Order #1 confirmed. Total: $12.50" (12.4)
- **TC-80**: Open the order history page → "Order #1" with "Coffee Mug × 1" (16.2)

### Blast Radius

**Safety fact:** Checkout lowers stock only with a conditional update, and a refused line rolls back the stock of each earlier line.

**Proof:** TC-66, TC-69

The repository has no code today, so no existing caller can break.

---

## Correctness Properties

Property tests use fast-check 4.1.1 in Vitest.

### Property 1: Cart total is the sum of the line subtotals

For any list of lines with unit prices from 0.01 to 9999.99 and quantities from 1 to 99, the cart total equals the sum of cents times quantity.

**Validates: Requirements 10.2, 11.3**

### Property 2: Money format round trip

For any amount from 0.00 to 999.99 with two decimals, formatting its cents gives "$" followed by the amount.

**Validates: Requirements 11.2**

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

### Design Approach

The code has one module for each part of the shop. A route calls the database through SQLAlchemy, and a page calls `lib/api.ts`.

### Flows

| Flow | Trigger | Data in | Data out |
|------|---------|---------|----------|
| Search products | `GET /products?q=` | The search term | The products whose name has the term |
| Show a product | `GET /products/{id}` | Product ID | The product, or 404 |
| Show the cart | `GET /cart` | The session cookie | The lines of the guest session |
| Add a product to the cart | `POST /cart/lines` | Product ID | The cart with one more unit |
| Change a quantity | `PATCH /cart/lines/{product_id}` | Product ID, quantity | The cart with the new quantity |
| Remove a line | `DELETE /cart/lines/{product_id}` | Product ID | The cart with no such line |
| Place an order | `POST /checkout` | The shipping address | The order, or the reason of the refusal |
| Show the orders | `GET /orders` | The session cookie | The orders, newest first |
| Set up the shop | The commands of `README.md` | None | A running shop with 20 products |

### Project Files

```text
backend/
├── alembic/
│   ├── versions/
│   │   └── 0001_….py       # 0001 to 0006, one table each
│   └── env.py              # reads DATABASE_URL
├── app/
│   ├── db.py               # engine, Base, get_db
│   ├── main.py             # the FastAPI app
│   ├── models.py           # the six models
│   └── schemas.py          # the bodies and the answers
├── tests/
│   └── conftest.py         # migrates one time, truncates before each test
├── alembic.ini
├── pytest.ini              # pythonpath = .
└── requirements.txt        # exact versions
db/
└── init/
    └── create-test-db.sql  # CREATE DATABASE shop_test
frontend/
├── app/
│   └── layout.tsx
├── lib/
│   └── types.ts            # the keys of the schemas
├── tests/
│   └── fixtures.ts         # the three products and address Ada
├── next.config.ts          # the rewrite of /api/*
├── package.json            # exact versions
└── vitest.config.ts        # jsdom, no e2e/
docker-compose.yml          # service db, image postgres:17.4; user, password and database shop
```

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

### Schemas

The bodies and the answers go in `backend/app/schemas.py`. Pydantic sends each `Money` value as a string with two decimals. The backend sends each error as `{"detail": …}`.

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

---

## Search products

A shopper opens the catalog or searches by name.

### User Interface

`ProductList({ products })` has one row for each product: its name, category and price. At stock 0, the row shows "Out of stock" (4.1). With no product, the page shows "No products found" (2.4).

### Files

```text
backend/
├── app/
│   └── catalog.py             # GET /products
└── tests/
    └── test_catalog.py
frontend/
├── app/
│   └── page.tsx               # the catalog, a server component
├── components/
│   ├── ProductList.tsx
│   └── SearchForm.tsx         # a GET form, field q
├── lib/
│   ├── api.ts                 # api, ApiError
│   └── money.ts               # toCents, formatUsd
└── tests/
    ├── money.test.ts
    └── product-list.test.tsx
```

### Call Tree

```text
/?q=<term>
├── api("/products?q=<term>")
│   └── GET /products?q=
│       └── SELECT products WHERE name ILIKE term ORDER BY id
└── ProductList({ products })
    └── formatUsd(toCents(price))
```

### Implementation

#### `GET /products?q=`

```python
@router.get("/products")
def list_products(q: str = "", db: Session = Depends(get_db)) -> list[ProductOut]:
    # %, _ and \ are escaped, so the term is plain text (2.1)
    term = f"%{escape_like(q)}%"
    # ILIKE ignores the case, and an empty term matches all (2.2, 2.3)
    return db.scalars(select(Product).where(Product.name.ilike(term, escape="\\")).order_by(Product.id))
```

#### `api<T>(path: string, init?: RequestInit): Promise<T>`

The base URL is `BACKEND_URL` on the server and `/api` in the browser. It throws `ApiError(status, detail)`.

#### `toCents(amount: string): number` and `formatUsd(cents: number): string`

```ts
export function toCents(amount: string): number {              // "44.98" -> 4498
  const [whole, frac = ""] = amount.split(".");
  return Number(whole) * 100 + Number(frac.padEnd(2, "0"));
}
export function formatUsd(cents: number): string {             // 4498 -> "$44.98"
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(cents / 100);
}
```

### Test Cases

Backend tests go in `backend/tests/` and run with `pytest`. Frontend tests go in `frontend/tests/` and run with `npx vitest run`.

- Session A and session B are two `TestClient` objects, each with its own cookie jar.
- Address Ada: "Ada Lovelace", "1 Main St", "Springfield", "12345", "US".
- Each case has this catalog, if it does not name empty tables:

| ID | Product | Category | Price | Stock |
|----|---------|----------|-------|-------|
| 1 | Coffee Mug | Kitchen | 12.50 | 5 |
| 2 | Tea Pot | Kitchen | 22.49 | 2 |
| 3 | Water Jug | Kitchen | 9.00 | 0 |

#### Unit Tests

Test the money and the cart through `frontend/lib/` (small):

- **TC-1**: Format the amount "44.98" → "$44.98" (11.2)

Test one component in jsdom, through its text and its buttons (small):

- **TC-6**: Render the product list with Coffee Mug → its row shows "Coffee Mug", "Kitchen" and "$12.50" (1.1)
- **TC-7**: Render the product list with no product → "No products found" (2.4)
- **TC-8**: Render the product list with Water Jug → its row shows "Out of stock" (4.1)

Test on the database `shop_test`, through the API (medium):

- **TC-23**: Search for "ug" → Coffee Mug and Water Jug, not Tea Pot (2.1)
- **TC-24**: Search for "MUG" → the list holds Coffee Mug (2.2)
- **TC-25**: Search for an empty term → all 3 products (2.3)
- **TC-26**: Search for "zzz" → an empty list (2.4)

#### Edge Cases

Test on the database `shop_test`, through the API (medium):

- **TC-71**: Search for "%" → an empty list (2.1)

---

## Show a product

A shopper opens one product.

### User Interface

`ProductDetail({ product })` shows all fields, and "In stock: 5" or "Out of stock". `not-found.tsx` shows "Product not found".

### Files

```text
backend/
├── app/
│   └── catalog.py               # GET /products/{id}
└── tests/
    └── test_product.py
frontend/
├── app/
│   └── products/
│       └── [id]/
│           ├── not-found.tsx
│           └── page.tsx         # a server component
├── components/
│   └── ProductDetail.tsx
├── lib/
│   └── api.ts                   # getProduct
└── tests/
    └── product-detail.test.tsx
```

### Call Tree

```text
/products/[id]
├── getProduct(id)
│   └── GET /products/{id}
│       └── db.get(Product, id)
├── null: notFound()
└── ProductDetail({ product })
```

### Implementation

#### `GET /products/{id}`

```python
@router.get("/products/{id}")
def get_product(id: int, db: Session = Depends(get_db)) -> ProductOut:
    product = db.get(Product, id)
    if product is None:
        # the page shows "Product not found" (3.2)
        raise HTTPException(404, f"product not found: {id}")
    return product
```

#### `getProduct(id: string): Promise<Product | null>`

It calls `api`, and gives `null` on 404 or 422.

### Test Cases

The data of `Search products`.

#### Unit Tests

Test one component in jsdom, through its text and its buttons (small):

- **TC-9**: Render the product detail of Coffee Mug → its description, "Kitchen", "$12.50" and "In stock: 5" (3.1)
- **TC-10**: Render the product detail of Water Jug → "Out of stock" (4.1)
- **TC-12**: Render the not-found page of a product → "Product not found" (3.2)

Test on the database `shop_test`, through the API (medium):

- **TC-27**: Get product 1 → name Coffee Mug, its description, category "Kitchen", price "12.50", stock 5 (3.1)
- **TC-28**: Get product 9999 → 404 "product not found: 9999" (3.2)
- **TC-29**: Get product 3 → price "9.00" (11.1)

---

## Show the cart

A shopper opens the cart. A browser with no known session gets a new one.

### User Interface

`CartView` shows each line with its subtotal, "Total: $57.48" and the link "Checkout". With no line, it shows "Your cart is empty" and no link (10.3).

### Files

```text
backend/
├── app/
│   ├── cart.py             # GET /cart
│   └── session.py          # guest_session
└── tests/
    └── test_session.py
frontend/
├── app/
│   └── cart/
│       └── page.tsx        # a client component
├── components/
│   └── CartView.tsx
├── lib/
│   └── cart.ts             # lineSubtotal, cartTotal
└── tests/
    ├── cart-view.test.tsx
    └── cart.test.ts
```

### Call Tree

```text
/cart
├── api("/cart")
│   └── GET /cart
│       ├── guest_session(request, response, db)
│       │   └── INSERT guest_sessions, commit, set the cookie
│       └── SELECT cart_lines
└── CartView({ cart, onQuantity, onRemove })
    ├── lineSubtotal(line)
    └── cartTotal(lines)
```

### Implementation

#### `guest_session(request: Request, response: Response, db: Session = Depends(get_db)) -> GuestSession`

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

#### `lineSubtotal(line: CartLine): number` and `cartTotal(lines: CartLine[]): number`

```ts
export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
export const cartTotal = (lines: CartLine[]) => lines.reduce((sum, l) => sum + lineSubtotal(l), 0);
```

### Test Cases

The data of `Search products`.

#### Unit Tests

Test the money and the cart through `frontend/lib/` (small):

- **TC-2**: Cart total of two lines, 0.10 × 1 and 0.20 × 1 → "$0.30" (11.3)
- **TC-3**: Line subtotal of Tea Pot × 2 → "$44.98" (10.1)
- **TC-4**: Cart total of Coffee Mug × 1 and Tea Pot × 2 → "$57.48" (10.2)

Test one component in jsdom, through its text and its buttons (small):

- **TC-13**: Render the cart view with Tea Pot × 2 → its row shows "Tea Pot", "$22.49", quantity 2 and "$44.98" (10.1)
- **TC-14**: Render the cart view with Coffee Mug × 1 and Tea Pot × 2 → "Total: $57.48" (10.2)
- **TC-15**: Render the cart view with no line → "Your cart is empty" (10.3)
- **TC-16**: Render the cart view with no line → no "Checkout" link (10.3)

Test on the database `shop_test`, through the API (medium):

- **TC-30**: Get the cart with no cookie → a `session_id` cookie with HttpOnly (5.1)
- **TC-31**: Get the cart with no cookie → the session ID has 43 characters, which is 256 bits (5.1)
- **TC-32**: Get the cart with cookie "unknown" → a new `session_id` cookie that is not "unknown" (5.3)
- **TC-33**: Get the cart with cookie "unknown" → no line (5.3)

#### Integration Tests

Test on the database `shop_test`, through the API (medium):

- **TC-59**: Session A adds Coffee Mug, then gets the cart → one line, Coffee Mug × 1 (5.2)
- **TC-60**: Session A adds Coffee Mug, then session B gets the cart → no line (5.4)

---

## Add a product to the cart

A shopper adds one unit of a product.

### User Interface

The button "Add to cart" is disabled at stock 0 (4.2). After a click, it shows "Added to cart" or the `detail` of the backend.

### Files

```text
backend/
├── app/
│   └── cart.py                      # POST /cart/lines
└── tests/
    └── test_cart_add.py
frontend/
├── app/
│   └── products/
│       └── [id]/
│           └── page.tsx             # has the button
├── components/
│   └── AddToCartButton.tsx
└── tests/
    └── add-to-cart-button.test.tsx
```

### Call Tree

```text
AddToCartButton({ productId, stock })
└── api("/cart/lines", POST)
    └── POST /cart/lines
        ├── guest_session(request, response, db) → Show the cart
        ├── db.get(Product, product_id)
        └── INSERT or UPDATE cart_lines, commit
```

### Implementation

#### `POST /cart/lines`

```python
product = db.get(Product, body.product_id)
if product is None:
    # 404 product not found (6.3)
    raise not_found(body.product_id)
line = db.get(CartLine, (guest.id, product.id))
# a second add raises the quantity (6.2)
quantity = line.quantity + 1 if line else 1
if quantity > product.stock:
    # 409, and the cart stays unchanged (8.1, 8.2)
    raise HTTPException(409, f"not enough stock: {product.name}")
save(line, quantity)
db.commit()
return cart_of(guest)
```

### Test Cases

The data of `Search products`.

#### Unit Tests

Test one component in jsdom, through its text and its buttons (small):

- **TC-11**: Render the product detail of Water Jug → the "Add to cart" button is disabled (4.2)

Test on the database `shop_test`, through the API (medium):

- **TC-34**: Add Coffee Mug to an empty cart → one line, Coffee Mug, quantity 1 (6.1)
- **TC-35**: Add Coffee Mug two times → quantity 2 (6.2)
- **TC-36**: Add product 9999 → 404 "product not found: 9999" (6.3)
- **TC-37**: Add Water Jug → 409 "not enough stock: Water Jug" (8.1)
- **TC-38**: Add Water Jug → the cart has no line (8.1)
- **TC-45**: Add Tea Pot three times → the third add gives 409 "not enough stock: Tea Pot" (8.2)
- **TC-46**: Add Tea Pot three times → quantity stays 2 (8.2)

#### Edge Cases

Test one component in jsdom, through its text and its buttons (small):

- **TC-75**: Render the product detail of Coffee Mug → the "Add to cart" button is enabled (4.2)

---

## Change a quantity

A shopper sets the quantity of a line.

### Files

```text
backend/
├── app/
│   └── cart.py                # PATCH /cart/lines/{product_id}
└── tests/
    └── test_cart_quantity.py
```

### Call Tree

```text
CartView.onQuantity(productId, quantity)
└── api("/cart/lines/<id>", PATCH)
    └── PATCH /cart/lines/{product_id}
        ├── guest_session(request, response, db) → Show the cart
        └── UPDATE cart_lines, commit
```

### Implementation

#### `PATCH /cart/lines/{product_id}`

| Status | When |
|--------|------|
| 200 | `CartOut` with the new quantity |
| 404 | `line not in cart: {product_id}` |
| 409 | `not enough stock: {name}`, and the quantity stays |
| 422 | The quantity is below 1 or not whole. `SetQuantity` checks it |

### Test Cases

The data of `Search products`.

#### Unit Tests

Test on the database `shop_test`, through the API (medium):

- **TC-39**: Set Coffee Mug from 1 to 3 → quantity 3 (7.1)
- **TC-40**: Set Coffee Mug from 1 to 0 → 422 (7.2)
- **TC-41**: Set Coffee Mug from 1 to 0 → quantity stays 1 (7.2)
- **TC-42**: Set Coffee Mug from 1 to 2.5 → 422 (7.2)
- **TC-43**: Set Coffee Mug from 1 to 6 → 409 "not enough stock: Coffee Mug" (8.3)
- **TC-44**: Set Coffee Mug from 1 to 6 → quantity stays 1 (8.3)

#### Edge Cases

Test on the database `shop_test`, through the API (medium):

- **TC-72**: Set Coffee Mug from 1 to 5, its stock → quantity 5 (7.1)

---

## Remove a line

A shopper removes a product from the cart.

### Files

```text
backend/
├── app/
│   └── cart.py              # DELETE /cart/lines/{product_id}
└── tests/
    └── test_cart_remove.py
```

### Call Tree

```text
CartView.onRemove(productId)
└── api("/cart/lines/<id>", DELETE)
    └── DELETE /cart/lines/{product_id}
        ├── guest_session(request, response, db) → Show the cart
        └── DELETE cart_lines, commit
```

### Implementation

#### `DELETE /cart/lines/{product_id}`

| Status | When |
|--------|------|
| 200 | `CartOut` with no such line |
| 404 | `line not in cart: {product_id}` |

### Test Cases

The data of `Search products`.

#### Unit Tests

Test on the database `shop_test`, through the API (medium):

- **TC-47**: Remove Coffee Mug from a cart with Coffee Mug × 1 → no line (9.1)
- **TC-48**: Remove Tea Pot from a cart with only Coffee Mug → 404 "line not in cart: 2" (9.2)

---

## Place an order

A shopper sends the address, and the cart becomes an order.

### User Interface

`CheckoutForm` shows "Required" below each empty field and does not submit. The `detail` of a 409 or 422 is above the form. `OrderConfirmation` shows "Order #7 confirmed. Total: $25.00".

### Files

```text
backend/
├── app/
│   ├── checkout.py                  # POST /checkout
│   └── payment.py                   # charge
└── tests/
    └── test_checkout.py
frontend/
├── app/
│   └── checkout/
│       └── page.tsx                 # a client component
├── components/
│   ├── CheckoutForm.tsx
│   └── OrderConfirmation.tsx
├── e2e/
│   ├── global-setup.ts              # migrates, truncates and seeds shop_test
│   └── shop.spec.ts
├── lib/
│   └── address.ts                   # addressErrors
├── tests/
│   ├── address.test.ts
│   ├── checkout-form.test.tsx
│   └── order-confirmation.test.tsx
└── playwright.config.ts             # optional
```

### Call Tree

```text
CheckoutForm({ onSubmit })
├── addressErrors(address)
└── api("/checkout", POST)
    └── POST /checkout
        ├── guest_session(request, response, db) → Show the cart
        ├── SELECT guest_sessions FOR UPDATE
        ├── UPDATE products, one for each line
        ├── charge(total)
        ├── INSERT orders, order_lines
        └── DELETE cart_lines, commit
OrderConfirmation({ order })
```

### Implementation

#### `POST /checkout`

```python
with db.begin():
    # a second checkout waits here, then sees an empty cart (15.1)
    lock(guest)
    lines = cart_lines(guest)  # ordered by product_id
    if not lines:
        raise HTTPException(409, "cart is empty")
    for line in lines:
        # no row changes if the stock is short. The rollback undoes the earlier lines (14.1, 14.2)
        if lower_stock(line).rowcount == 0:
            raise HTTPException(409, f"not enough stock: {line.product.name}")
    total = sum(l.product.price * l.quantity for l in lines)
    if not charge(total):
        raise HTTPException(402, "payment failed")
    order = insert_order(guest, body, lines, total)
    delete_lines(guest)
return order  # 201
```

An address field that is empty gives 422, and `loc` names the field (13.1).

#### `lower_stock(line: CartLine) -> Result`

```sql
UPDATE products SET stock = stock - :quantity WHERE id = :id AND stock >= :quantity
```

#### `charge(amount: Decimal) -> bool`

The fake payment: it calls no service and returns `True`.

#### `addressErrors(a: ShippingAddress): Partial<Record<keyof ShippingAddress, "Required">>`

Each field that is empty after a trim gets "Required" (13.2).

### Test Cases

The data of `Search products`.

#### Unit Tests

Test the money and the cart through `frontend/lib/` (small):

- **TC-5**: Address Ada with street "   " → only street has "Required" (13.2)

Test one component in jsdom, through its text and its buttons (small):

- **TC-17**: Submit the checkout form with an empty street → "Required" below Street (13.2)
- **TC-18**: Submit the checkout form with an empty street → the submit handler is not called (13.2)
- **TC-19**: Render the confirmation of order 7 with total 25.00 → "Order #7 confirmed. Total: $25.00" (12.4)

Test on the database `shop_test`, through the API (medium):

- **TC-49**: Check out Coffee Mug × 2 with address Ada → 201, total "25.00", one line Coffee Mug × 2 at "12.50" (12.1)
- **TC-50**: Check out Coffee Mug × 2 → Coffee Mug has stock 3 (12.2)
- **TC-51**: Check out Coffee Mug × 2 → the cart has no line (12.3)
- **TC-52**: Check out Coffee Mug × 1 with city "   " → 422, and the error `loc` names "city" (13.1)
- **TC-53**: Check out with a new session → 409 "cart is empty" (15.1)

#### Integration Tests

Test on the database `shop_test`, through the API (medium):

- **TC-63**: Session A checks out Coffee Mug × 1, then checks out again → 409 "cart is empty" (15.1)
- **TC-64**: Session A checks out Coffee Mug × 1 two times → the orders hold 1 order (15.1)
- **TC-65**: A holds Coffee Mug × 1 and Tea Pot × 2. B buys Tea Pot × 1. A checks out → 409 "not enough stock: Tea Pot" (14.1)
- **TC-66**: The TC-65 flow → Coffee Mug still has stock 5 (14.2)
- **TC-67**: The TC-65 flow → the cart of A still holds Coffee Mug × 1 and Tea Pot × 2 (14.2)
- **TC-68**: The TC-65 flow → the orders of A are an empty list (14.2)
- **TC-69**: A and B each hold Tea Pot × 2 and check out in two threads at one time → one 201 and one 409 (14.3)
- **TC-70**: The TC-69 flow → Tea Pot has stock 0 (14.3)

#### Edge Cases

Test on the database `shop_test`, through the API (medium):

- **TC-73**: Check out Tea Pot × 2, its stock → 201, and Tea Pot has stock 0 (14.1)

Test on the database `shop_test`, through `seed(db)` and the models (medium):

- **TC-74**: Set the stock of Coffee Mug to -1 with SQL → `IntegrityError` (14.3)

#### End-to-End Tests

The cases run in order in one browser context. Test in the framework Playwright, through the browser (large):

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

## Show the orders

A shopper opens the order history.

### User Interface

`OrderList` shows "Order #7", the UTC date, "Coffee Mug × 2" and the total. With no order, it shows "No orders yet" (16.3).

### Files

```text
backend/
├── app/
│   └── orders.py            # GET /orders
└── tests/
    └── test_orders.py
frontend/
├── app/
│   └── orders/
│       └── page.tsx         # a client component
├── components/
│   └── OrderList.tsx
└── tests/
    └── order-list.test.tsx
```

### Call Tree

```text
/orders
├── api("/orders")
│   └── GET /orders
│       ├── guest_session(request, response, db) → Show the cart
│       └── SELECT orders ORDER BY created_at DESC, id DESC
└── OrderList({ orders })
```

### Implementation

#### `GET /orders`

It gives only the orders of the guest session, by `created_at` and then `id`, newest first (5.4, 16.1).

### Test Cases

The data of `Search products`.

#### Unit Tests

Test one component in jsdom, through its text and its buttons (small):

- **TC-20**: Render the order list with order 7, 2026-12-15T10:00:00Z, Coffee Mug × 2, total 25.00 → "Order #7", "2026-12-15", "Coffee Mug × 2", "$25.00" (16.2)
- **TC-21**: Render the order list with no order → "No orders yet" (16.3)
- **TC-22**: Render the order list with orders 8 and 7 in that order → "Order #8" comes before "Order #7" (16.1)

#### Integration Tests

Test on the database `shop_test`, through the API (medium):

- **TC-61**: Session A checks out Coffee Mug × 1, then session B gets the orders → an empty list (5.4)
- **TC-62**: Session A checks out Coffee Mug, then Tea Pot, then gets the orders → the Tea Pot order comes first (16.1)

---

## Set up the shop

A developer starts the shop with the commands of the README.

### Files

```text
backend/
├── app/
│   └── seed.py         # seed, python -m app.seed
└── tests/
    ├── test_readme.py
    └── test_seed.py
README.md               # the seven commands, in order
```

### Call Tree

```text
docker compose up -d
alembic upgrade head
python -m app.seed
└── seed(db)
    └── INSERT categories, products ON CONFLICT DO NOTHING
uvicorn app.main:app
npm run dev
```

### Implementation

#### `seed(db: Session) -> None`

It inserts 4 categories and 20 products with `ON CONFLICT (name) DO NOTHING`, so a second run changes nothing (17.3).

- Categories: Kitchen, Books, Stationery, Garden, with 5 products each
- Kitchen holds "Coffee Mug" at 12.50 with stock 10
- One product has stock 0

### Test Cases

The data of `Search products`.

#### Unit Tests

Test on the database `shop_test`, through `seed(db)` and the models (medium):

- **TC-54**: Seed empty tables → 20 products in 4 categories (17.1)
- **TC-55**: Seed empty tables → each product has a name, a description, a price above 0.00 and stock 0 or more (17.2)
- **TC-56**: Seed empty tables two times → 20 products in 4 categories (17.3)

Test the order of the commands through the text of `README.md` (small):

- **TC-57**: Read `README.md` → in order: `docker compose up -d`, `alembic upgrade head`, `python -m app.seed`, `uvicorn app.main:app`, `npm run dev`, `pytest`, `npx vitest run` (18.1)

#### Integration Tests

Test on the database `shop_test`, through the API (medium):

- **TC-58**: Seed empty tables, then list the products → 20 products in one response (1.2)

---

## Correctness Properties

Property tests use fast-check 4.1.1 in Vitest.

### Property 1: Cart total is the sum of the line subtotals

For any list of lines with unit prices from 0.01 to 9999.99 and quantities from 1 to 99, the cart total equals the sum of cents times quantity.

**Validates: Requirements 10.2, 11.3**

### Property 2: Money format round trip

For any amount from 0.00 to 999.99 with two decimals, formatting its cents gives "$" followed by the amount.

**Validates: Requirements 11.2**

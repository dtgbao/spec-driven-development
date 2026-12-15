# Design Document: shop-core

## Overview

All code is new: a FastAPI Shop API in `backend/`, a Next.js Shop UI in `frontend/`, and Postgres in Docker Compose. The Shop API owns all state and all money arithmetic. The Shop UI renders view objects that pure functions in `frontend/lib/` build, so Vitest tests the UI rules in Node.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Owner of totals | Shop API computes Line Totals and Cart Total | One owner. The Shop UI only formats the strings |
| UI test seam | Pages render view objects from `frontend/lib/` | Vitest tests each UI criterion with no browser and no DOM library |
| Browser to Shop API | Next.js rewrites `/api/*` to FastAPI | Same origin, so the HTTP-only cookie needs no CORS |
| Session Cookie | `shop_session`, UUID4, HttpOnly, SameSite=Lax, Max-Age 30 days | The Cart stays after a browser restart |
| Stock guard at checkout | Lock cart products with `FOR UPDATE`; CHECK `stock >= 0` | Two checkouts cannot sell one unit two times |
| Migrations | One Alembic revision per table, 0001 to 0006 | The constraint: one migration for each table change |
| Test database | `shop_test` in the same Postgres container | Tests migrate and truncate it, and keep dev data |
| Versions | Python 3.13, Node 24 LTS, `postgres:17`; exact package pins | The user's choice. Each dependency has one exact version |

---

## Architecture

The Shop UI calls the Shop API, and only the Shop API reads and writes Postgres.

```mermaid
flowchart LR
  B[Browser] -->|pages and /api/*| N[Next.js Shop UI :3000]
  N -->|catalog fetch from server components| A[FastAPI Shop API :8000]
  N -->|rewrite /api/* with cookie| A
  A -->|SQLAlchemy, psycopg| P[(Postgres in Docker)]
  S[Seed Script] --> P
  M[Alembic] --> P
```

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Database | `docker-compose.yml`, `db/init/01-test-db.sql` | New. Image `postgres:17` only; init creates `shop_test` |
| Backend pins | `backend/pyproject.toml`, `backend/.python-version` | New. `requires-python = "~=3.13.0"`; each package `==` |
| Frontend pins | `frontend/package.json`, `frontend/package-lock.json`, `frontend/.nvmrc` | New. Node 24; exact versions, no range; lock file committed |
| Next.js config | `frontend/next.config.ts` | New. Rewrites `/api/*` to `API_URL` |
| Migrations | `backend/alembic/versions/0001_*.py` to `0006_*.py` | New. One table each |
| Models | `backend/app/models.py`, `backend/app/db.py` | New |
| Schemas | `backend/app/schemas.py` | New |
| Guest Session | `backend/app/session.py` | New |
| Catalog | `backend/app/catalog.py` | New. List, search, product |
| Cart | `backend/app/cart.py` | New. Lines, totals, stock check |
| Checkout and Orders | `backend/app/checkout.py` | New |
| Fake Payment | `backend/app/payment.py` | New |
| Seed Script | `backend/app/seed.py` | New. `python -m app.seed` |
| App | `backend/app/main.py` | New. Mounts the routers |
| Backend tests | `backend/tests/` | New |
| Shop UI pages | `frontend/app/` | New |
| UI logic | `frontend/lib/` | New. Views, money, API client |
| UI tests | `frontend/lib/*.test.ts` | New |
| README | `README.md` | New |

### Alternatives Considered

#### Shape A: Shop API owns totals (selected)

```python
# backend/app/cart.py
def line_total(price: Decimal, quantity: int) -> Decimal: ...
def build_cart(db: Session, session_id: UUID) -> CartOut: ...  # lines + total, as strings
```

```ts
// frontend/lib/money.ts
export function formatPrice(amount: string): string; // "44.98" -> "$44.98"
```

#### Shape B: Shop UI computes totals

```python
def build_cart(db: Session, session_id: UUID) -> CartOut: ...  # lines only, no total
```

```ts
// frontend/lib/cart.ts
export function lineTotalCents(unitPrice: string, quantity: number): number;
export function cartTotalCents(lines: CartLine[]): number;
```

**Reason:** Shape B gives the total two owners, because checkout must compute it on the server too. Criterion 10.2 also needs the total from the Shop API.

---

## Components and Interfaces

The Shop API mounts all routes below `/api`. Each route returns the JSON of a schema in Data Models.

### HTTP Routes

| Method | Path | Body | Success | Session |
|--------|------|------|---------|---------|
| GET | `/api/products?q=` | none | 200 `list[ProductOut]` | no |
| GET | `/api/products/{id}` | none | 200 `ProductOut` | no |
| GET | `/api/cart` | none | 200 `CartOut` | yes |
| POST | `/api/cart/lines` | `AddLine` | 200 `CartOut` | yes |
| PUT | `/api/cart/lines/{product_id}` | `SetQuantity` | 200 `CartOut` | yes |
| DELETE | `/api/cart/lines/{product_id}` | none | 200 `CartOut` | yes |
| POST | `/api/checkout` | `ShippingAddress` | 201 `OrderOut` | yes |
| GET | `/api/orders` | none | 200 `list[OrderOut]` | yes |

The product list orders by name. With `q`, it keeps each Product whose name contains `q` with case ignored: `Product.name.icontains(q, autoescape=True)`. An empty `q` keeps all.

### `guest_session(request: Request, response: Response, db: Session) -> UUID`

A FastAPI dependency in `app/session.py`. Each route with "Session: yes" uses it.

```python
COOKIE = "shop_session"

def guest_session(request, response, db) -> UUID:
    sid = parse_uuid(request.cookies.get(COOKIE))  # None if absent or not a UUID
    if sid is not None and db.get(GuestSession, sid) is not None:
        return sid
    sid = uuid4()
    db.add(GuestSession(id=sid))
    db.commit()
    response.set_cookie(COOKIE, str(sid), httponly=True, samesite="lax", max_age=30 * 86400)
    return sid
```

Each cart and order query filters on this ID.

### `check_stock(product: Product, quantity: int) -> None`

One stock rule in `app/cart.py`. Add, change and checkout call it.

```python
def check_stock(product: Product, quantity: int) -> None:
    if quantity > product.stock:
        raise HTTPException(409, f"not enough stock: {product.name}")
```

### `build_cart(db: Session, session_id: UUID) -> CartOut`

Reads the Cart Lines of the session with their products, ordered by product name. Each money value comes from `line_total`.

```python
def line_total(price: Decimal, quantity: int) -> Decimal:
    return price * quantity

total = sum((line_total(p.price, l.quantity) for l, p in rows), Decimal("0.00"))
```

### `add_line(body: AddLine, sid: UUID, db: Session) -> CartOut`

Gets the Product, or 404. Computes the new quantity as the old quantity plus `body.quantity`, calls `check_stock`, upserts the Cart Line and commits.

### `set_quantity(product_id: int, body: SetQuantity, sid: UUID, db: Session) -> CartOut`

Gets the Cart Line, or 404. Calls `check_stock` with `body.quantity`, stores it and commits.

### `remove_line(product_id: int, sid: UUID, db: Session) -> CartOut`

Deletes the Cart Line, or returns 404 if no row matched. Commits.

### `checkout(address: ShippingAddress, sid: UUID, db: Session) -> OrderOut`

Runs the steps of Checkout Processing.

### `list_orders(sid: UUID, db: Session) -> list[OrderOut]`

Returns the Orders of the session, ordered by `created_at` then `id`, both descending.

### `pay(total: Decimal) -> PaymentResult`

The Fake Payment in `app/payment.py`. It calls no external service.

```python
@dataclass(frozen=True)
class PaymentResult:
    success: bool

def pay(total: Decimal) -> PaymentResult:
    return PaymentResult(success=True)
```

### `seed(db: Session) -> None`

Loads `CATALOG` from `app/seed.py` with `INSERT … ON CONFLICT (name) DO NOTHING`, so a second run adds no row. `python -m app.seed` calls it and commits.

- 4 Categories: "Kitchen", "Stationery", "Apparel", "Home"
- 5 Products in each Category, each with a unique name
- One Product is "Coffee Mug"
- One Product has Stock 0; all prices are above 0.00

### Shop UI Pages

Each page calls one view function of `frontend/lib/` and renders its fields with shadcn/ui.

| Route | Kind | Data | View |
|-------|------|------|------|
| `/` with `?q=` | Server component, search form | `getProducts(q)` | `productCard` |
| `/products/[id]` | Server component, client `AddToCartButton` | `getProduct(id)` | `productPage` |
| `/cart` | Client component | `getCart`, `setQuantity`, `removeLine` | `cartView` |
| `/checkout` | Client component, address form | `checkout(address)` | `fieldErrors`, `confirmation` |
| `/orders` | Client component | `getOrders()` | `ordersView` |

### `frontend/lib/` Functions

The API client uses `API_URL` on the server and a relative URL in the browser. It throws `ApiError` for each status that is not 2xx, except a 404 in `getProduct`.

```ts
// lib/api.ts
export class ApiError extends Error { status: number; detail: unknown }
export function getProducts(q?: string): Promise<Product[]>;
export function getProduct(id: number): Promise<Product | null>; // null on 404
export function getCart(): Promise<Cart>;
export function addToCart(productId: number, quantity: number): Promise<Cart>;
export function setQuantity(productId: number, quantity: number): Promise<Cart>;
export function removeLine(productId: number): Promise<Cart>;
export function checkout(address: ShippingAddress): Promise<Order>;
export function getOrders(): Promise<Order[]>;

// lib/money.ts
export function formatPrice(amount: string): string; // "$" + amount

// lib/catalog.ts
export function stockState(stock: number): { label: string; canAdd: boolean };
export function productCard(p: Product): { name: string; price: string; href: string };
export function productPage(p: Product | null): ProductPageView; // null -> "Product not found"

// lib/cart.ts
export function cartView(cart: Cart): CartView; // emptyMessage, showCheckout, lines, total

// lib/checkout.ts
export const ADDRESS_FIELDS = ["full_name", "street", "city", "postal_code", "country"] as const;
export function fieldErrors(detail: unknown): Partial<Record<AddressField, string>>;
export function confirmation(order: Order): { orderId: string; total: string };

// lib/orders.ts
export function ordersView(orders: Order[]): OrdersView; // emptyMessage when no Order
```

`stockState` returns "Out of stock" and `canAdd: false` for Stock 0, else "N in stock" and `canAdd: true`. `fieldErrors` maps each 422 item with `loc` `["body", field]` to its `msg`.

---

## Checkout Processing

### Placing an Order

`POST /api/checkout` runs in one database transaction:

1. Validate the Shipping Address with Pydantic; a blank field gives 422
2. Read the Cart Lines of the session
3. Lock their products with `SELECT … FOR UPDATE`, ordered by product ID
4. If the Cart has no line, return 400 "cart is empty"
5. Call `check_stock` for each line
6. Sum the `line_total` of each line
7. Call `pay(total)`
8. Insert the Order with status "paid" and the address fields
9. Insert one order line per Cart Line, with the current unit price
10. Decrease the Stock of each product by its line quantity
11. Delete the Cart Lines of the session
12. Commit and return 201 with `OrderOut`

A refusal at step 1, 4 or 5 rolls back, so no Order, Stock or Cart row changes.

---

## Data Models

The Shop API owns six tables. Each table has its own Alembic revision.

```python
class Category(Base):            # 0001 categories
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)

class Product(Base):             # 0002 products
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))   # CHECK price > 0
    stock: Mapped[int]                                        # CHECK stock >= 0
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))

class GuestSession(Base):        # 0003 guest_sessions
    id: Mapped[UUID] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

class CartLine(Base):            # 0004 cart_lines
    session_id: Mapped[UUID] = mapped_column(ForeignKey("guest_sessions.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    quantity: Mapped[int]                                     # CHECK quantity >= 1

class Order(Base):               # 0005 orders
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("guest_sessions.id"), index=True)
    status: Mapped[str] = mapped_column(Text)                 # "paid"
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    full_name: Mapped[str] = mapped_column(Text)
    street: Mapped[str] = mapped_column(Text)
    city: Mapped[str] = mapped_column(Text)
    postal_code: Mapped[str] = mapped_column(Text)
    country: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

class OrderLine(Base):           # 0006 order_lines
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))  # price at checkout
    quantity: Mapped[int]                                     # CHECK quantity >= 1
```

The Pydantic schemas give each amount as a string with 2 decimal places.

```python
Money = Annotated[Decimal, PlainSerializer(lambda v: f"{v:.2f}", return_type=str)]
NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class ProductOut(BaseModel):   id: int; name: str; price: Money; category: str; stock: int
class AddLine(BaseModel):      product_id: int; quantity: int = Field(ge=1)
class SetQuantity(BaseModel):  quantity: int = Field(ge=1)
class CartLineOut(BaseModel):  product_id: int; name: str; unit_price: Money; quantity: int; line_total: Money
class CartOut(BaseModel):      lines: list[CartLineOut]; total: Money
class ShippingAddress(BaseModel):
    full_name: NonBlank; street: NonBlank; city: NonBlank; postal_code: NonBlank; country: NonBlank
class OrderLineOut(BaseModel): product_id: int; name: str; unit_price: Money; quantity: int; line_total: Money
class OrderOut(BaseModel):
    id: int; created_at: datetime; status: str; total: Money
    shipping_address: ShippingAddress; lines: list[OrderLineOut]
```

---

## Error Handling

The Shop API returns FastAPI errors with `detail`.

| Condition | Guard | Error message |
|-----------|-------|---------------|
| Product ID does not exist | `db.get(Product, id) is None` | 404 `"product not found: {id}"` |
| Quantity below 1 | `Field(ge=1)` | 422 with `loc` `["body", "quantity"]` |
| Line quantity above Stock | `check_stock` | 409 `"not enough stock: {name}"` |
| Product not in Cart | no Cart Line row | 404 `"product not in cart: {product_id}"` |
| Blank address field | `NonBlank` | 422 with `loc` `["body", field]` |
| Empty Cart at checkout | no Cart Line row | 400 `"cart is empty"` |
| Unknown or bad cookie | `guest_session` | No error. New Guest Session and cookie |
| Stock write below 0 | CHECK `stock >= 0` | `IntegrityError`; the row lock makes it unreachable |

---

## Testing Strategy

Backend tests are in `backend/tests/` and use pytest. Frontend tests are `frontend/lib/*.test.ts` and use Vitest in the Node environment.

- Test database: `TEST_DATABASE_URL`, default `postgresql+psycopg://shop:shop@localhost:5432/shop_test`
- Session fixture: run `alembic upgrade head` on the test database
- Each test: truncate all tables with `RESTART IDENTITY CASCADE`
- Catalog: Category "Kitchen" with "Coffee Mug" 19.99 Stock 5, "Tea Towel" 5.00 Stock 10, "Water Jug" 12.50 Stock 0
- Address: "Ada Lovelace", "1 Main St", "Springfield", "12345", "US"
- Clients A and B: two `TestClient` objects, each with its own cookie jar
- Standard Cart: 2 "Coffee Mug" and 1 "Tea Towel"
- UI fixtures: Product 1 "Coffee Mug", "19.99", "Kitchen", Stock 5

### Seams

- **S1**: Shop API over HTTP, through `TestClient(app)` on `shop_test`. Catches: routes, status codes, cookies, SQL, money format. Misses: the Shop UI.
- **S2**: `seed(db)`. Catches: counts, fields, a second run. Misses: the `python -m app.seed` entry point.
- **S3**: `pay(total)`. Catches: the payment result. Misses: nothing else.
- **S4**: `frontend/lib/` functions under Vitest. Catches: price format, view states, error mapping. Misses: JSX that ignores the view, styles.

### Unit Tests

Test the Seed Script on an empty database through `seed` (S2):

- **TC-1**: Run the seed → 4 Categories (1.1)
- **TC-2**: Run the seed → 20 Products, each with one of the 4 Categories (1.2)
- **TC-3**: Run the seed, read each Product → name not empty, price above 0.00, Stock 0 or more (1.3)

Test the Fake Payment through `pay` (S3):

- **TC-4**: Pay 44.98 → success is true (12.1)

Test the UI rules through `frontend/lib/` (S4):

- **TC-5**: Build the card of Product 1 → name "Coffee Mug", price "$19.99", link "/products/1" (2.3)
- **TC-6**: Build the page view of Product 1 → "Coffee Mug", "Kitchen", "$19.99", "5 in stock", add button on (4.1)
- **TC-7**: Get Product 99 with a fetch stub that returns 404 → null (4.3)
- **TC-8**: Build the page view of no Product → message "Product not found" (4.3)
- **TC-9**: Get the stock state of Stock 0 → "Out of stock", add button off (7.3)
- **TC-10**: Build the cart view of 2 "Coffee Mug" at "19.99", line total "39.98" → "Coffee Mug", "$19.99", 2, "$39.98" (10.1)
- **TC-11**: Build the cart view of a Cart with no line → "Your cart is empty", no checkout button (10.4)
- **TC-12**: Build the confirmation of Order 7 with total "44.98" → order ID "7", total "$44.98" (11.4)
- **TC-13**: Map a 422 item with loc body and city, msg "String should have at least 1 character" → city error is that msg (13.3)
- **TC-14**: Build the orders view of no Order → "No orders yet" (16.3)

### Integration Tests

Test the catalog through the Shop API (S1):

- **TC-15**: List the products → "Coffee Mug", "Tea Towel", "Water Jug" in one response, in this order (2.1)
- **TC-16**: List the products → "Coffee Mug" has its ID, price "19.99", category "Kitchen", stock 5 (2.2)
- **TC-17**: Search "offee" → only "Coffee Mug" (3.1)
- **TC-18**: Search "MUG" → "Coffee Mug" (3.2)
- **TC-19**: Search "xyz" → empty list (3.3)
- **TC-20**: Search with an empty text → the 3 Products (3.4)
- **TC-21**: Get Product 999 → 404 "product not found: 999" (4.2)

Test the Guest Session through the Shop API (S1):

- **TC-22**: Client A gets the cart with no cookie → 200, an HttpOnly `shop_session` cookie that holds a UUID (5.1)
- **TC-23**: Client A gets the cart two times → the second response sets no cookie (5.2)
- **TC-24**: Client A sends a random UUID that is not stored → a new cookie with another UUID (5.3)
- **TC-25**: Client A adds "Coffee Mug" and checks out → Client B gets an empty cart and no Order (5.4)

Test the cart through the Shop API (S1):

- **TC-26**: Add "Coffee Mug" with quantity 2 → one Cart Line, quantity 2 (6.1)
- **TC-27**: Add "Coffee Mug" with quantity 2, then 1 → one Cart Line, quantity 3 (6.2)
- **TC-28**: Add "Coffee Mug" with quantity 0 → 422, the Cart is empty (6.3)
- **TC-29**: Add Product 999 → 404 "product not found: 999", the Cart is empty (6.4)
- **TC-30**: Add "Coffee Mug" with quantity 6 → 409 "not enough stock: Coffee Mug", the Cart is empty (7.1)
- **TC-31**: Add 2 "Coffee Mug", then set quantity 6 → 409, quantity stays 2 (7.1)
- **TC-32**: Set the quantity of a "Coffee Mug" line from 2 to 4 → quantity 4 (8.1)
- **TC-33**: Set the quantity of a "Coffee Mug" line to 0 → 422, quantity stays 2 (8.2)
- **TC-34**: Set the quantity of "Tea Towel" with no line → 404 "product not in cart: 2" (8.3)
- **TC-35**: Remove a "Coffee Mug" line → the Cart has no line (9.1)
- **TC-36**: Remove "Tea Towel" with no line → 404 "product not in cart: 2" (9.2)
- **TC-37**: Get the Standard Cart → total "44.98" (10.2)
- **TC-38**: Get the Standard Cart → unit prices "19.99" and "5.00", line totals "39.98" and "5.00", as strings (10.3)

Test the checkout through the Shop API (S1):

- **TC-39**: Check out the Standard Cart → 201, 2 lines at "19.99" and "5.00", the address, total "44.98" (11.1)
- **TC-40**: Check out the Standard Cart → Stock of "Coffee Mug" is 3, of "Tea Towel" is 9 (11.2)
- **TC-41**: Check out the Standard Cart, then get the cart → no line (11.3)
- **TC-42**: Check out the Standard Cart → status "paid" (12.2)
- **TC-43**: Check out with city "   " → 422 with loc body and city (13.1)
- **TC-44**: Check out the Standard Cart with an empty full name → 422, no Order, the Cart keeps its 2 lines (13.2)
- **TC-45**: Check out an empty Cart → 400 "cart is empty", no Order (14.1)
- **TC-46**: Add 3 "Coffee Mug", set its Stock to 2 in the database, check out → 409 "not enough stock: Coffee Mug" (15.1)
- **TC-47**: After the refusal of TC-46 → no Order, Stock of "Coffee Mug" is 2, the Cart keeps 3 (15.2)

Test the order history through the Shop API (S1):

- **TC-48**: Check out 1 "Tea Towel", then 1 "Coffee Mug", get the orders → the "Coffee Mug" Order is first (16.1)
- **TC-49**: Check out the Standard Cart, get the orders → ID, date, status "paid", total "44.98", 2 lines (16.2)

### Edge Cases

Test the boundaries through the Seed Script (S2):

- **TC-50**: Run the seed two times → 20 Products and 4 Categories (1.4)

Test the boundaries through the Shop API (S1):

- **TC-51**: Add "Coffee Mug" with quantity 5, equal to its Stock → 200, quantity 5 (7.2)
- **TC-52**: Send the cookie "not-a-uuid" → a new cookie with a UUID (5.3)
- **TC-53**: Add 5 "Coffee Mug" and check out → 201, Stock of "Coffee Mug" is 0 (15.3)
- **TC-54**: Set the Stock of "Coffee Mug" to -1 with SQL → `IntegrityError` (15.3)

### Blast Radius

**Safety fact:** Checkout runs in one transaction, so a refused checkout changes no Order, Stock or Cart row.

**Proof:** TC-47

#### Risks

- None: the repo has no code that the change can break.

---

## Correctness Properties

### Property 1: The Cart Total is the sum of the Line Totals

For any Cart, the total equals the sum of unit price times quantity of each line, as a string with 2 decimal places.

**Validates: Requirements 10.2, 10.3**

### Property 2: Stock never goes below 0

For any sequence of adds, changes and checkouts, each Stock stays 0 or more, and decreases only by the quantity of an Order line.

**Validates: Requirements 11.2, 15.3**

### Property 3: Search keeps only matching names

For any text, each Product in the search result has a name that contains the text with case ignored, and no other Product does.

**Validates: Requirements 3.1, 3.4**

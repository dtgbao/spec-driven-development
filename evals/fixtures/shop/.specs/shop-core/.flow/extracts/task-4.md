# Task 4: Search products by name

Spec: .specs/shop-core
Kind: behavior

_Requirements: 2.1, 2.2, 2.3, 2.4_
- 4.1 Write failing tests and `conftest.py` with the shared setup (TC-23, TC-24, TC-25, TC-26, TC-71)
- 4.2 Add `ProductOut` and the `Money` serializer
- 4.3 Add `GET /products?q=`, ordered by `id`
- 4.4 Match with `ILIKE`, with `%`, `_` and `\` escaped
**Acceptance:** a search for "MUG" gives Coffee Mug, and "%" gives no product.
- _Design: HTTP API; Schemas; Key Decisions; Error Handling; TC-23; TC-24; TC-25; TC-26; TC-71_
- _Files: backend/tests/conftest.py, backend/tests/test_catalog.py, backend/app/schemas.py, backend/app/catalog.py, backend/app/main.py_
- _Verify: `cd backend && .venv/bin/pytest tests/test_catalog.py`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 4`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 4`

## Criteria

- 2.1 WHEN the shopper searches for a term, THE catalog page SHALL show only the products whose name contains the term, with no regard to case.
- 2.2 WHEN the shopper searches for "MUG", THE catalog page SHALL show a product named "Coffee Mug".
- 2.3 WHEN the search term is empty, THE catalog page SHALL show all products.
- 2.4 IF no product name contains the term, THEN THE catalog page SHALL show "No products found".

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-23 | S1 | Search for "ug" | Coffee Mug and Water Jug, not Tea Pot | 2.1 |
| TC-24 | S1 | Search for "MUG" | the list holds Coffee Mug | 2.2 |
| TC-25 | S1 | Search for an empty term | all 3 products | 2.3 |
| TC-26 | S1 | Search for "zzz" | an empty list | 2.4 |
| TC-71 | S1 | Search for "%" | an empty list | 2.1 |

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

## Design: HTTP API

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

## Design: Schemas (`backend/app/schemas.py`)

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

## Design: Key Decisions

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

## Design: Error Handling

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

## Full test commands

None yet. The last task runs the suites that the tasks create.

`spec.py` runs `docker compose up -d --wait db` before each verify command. Do not run it in the verify command.

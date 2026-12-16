# Task 11: Place an order from the cart

Spec: .specs/shop-core
Kind: behavior

_Requirements: 12.1, 12.2, 12.3, 13.1, 14.1, 14.2, 14.3, 15.1_
- 11.1 Write failing tests (TC-49, TC-50, TC-51, TC-52, TC-53, TC-63, TC-64, TC-65, TC-66, TC-67, TC-68, TC-69, TC-70, TC-73, TC-74)
- 11.2 Add `charge(amount)` that returns `True`
- 11.3 Add `ShippingAddress`, `OrderOut` and `POST /checkout`
- 11.4 Lock the guest session row first
- 11.5 Refuse an empty cart with 409 "cart is empty"
- 11.6 Lower stock with the conditional update, in `product_id` order
- 11.7 Roll back and refuse with 409 when the update changes no row
- 11.8 Record the order and its lines, then empty the cart
**Acceptance:** a refused checkout leaves cart, stock and orders unchanged, and stock never goes below 0.
- _Design: Placing an Order; charge; HTTP API; Schemas; Error Handling; Key Decisions; TC-49; TC-50; TC-51; TC-52; TC-53; TC-63; TC-64; TC-65; TC-66; TC-67; TC-68; TC-69; TC-70; TC-73; TC-74_
- _Files: backend/tests/test_checkout.py, backend/app/payment.py, backend/app/checkout.py, backend/app/schemas.py, backend/app/main.py_
- _Verify: `cd backend && .venv/bin/pytest tests/test_checkout.py`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 11`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 11`

## Criteria

- 12.1 WHEN the shopper submits a complete shipping address with a cart that is not empty, THE backend SHALL record a paid order with the cart lines, the address and the order total.
- 12.2 WHEN the backend records the order, THE backend SHALL lower the stock of each product by the quantity of its line.
- 12.3 WHEN the backend records the order, THE cart of the session SHALL be empty.
- 13.1 IF a shipping address field is empty or holds only spaces, THEN THE backend SHALL refuse the checkout with HTTP status 422 and name the field.
- 14.1 IF the quantity of a cart line is more than the stock at checkout, THEN THE backend SHALL refuse the checkout with HTTP status 409 and name the product.
- 14.2 IF the backend refuses a checkout, THEN THE backend SHALL keep the cart, the stock and the order history unchanged.
- 14.3 THE backend SHALL keep the stock of each product at 0 or more, also when two checkouts run at the same time.
- 15.1 IF the cart is empty at checkout, THEN THE backend SHALL refuse the checkout with HTTP status 409 and record no order.

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-49 | S1 | Check out Coffee Mug × 2 with address Ada | 201, total "25.00", one line Coffee Mug × 2 at "12.50" | 12.1 |
| TC-50 | S1 | Check out Coffee Mug × 2 | Coffee Mug has stock 3 | 12.2 |
| TC-51 | S1 | Check out Coffee Mug × 2 | the cart has no line | 12.3 |
| TC-52 | S1 | Check out Coffee Mug × 1 with city "   " | 422, and the error `loc` names "city" | 13.1 |
| TC-53 | S1 | Check out with a new session | 409 "cart is empty" | 15.1 |
| TC-63 | S1 | Session A checks out Coffee Mug × 1, then checks out again | 409 "cart is empty" | 15.1 |
| TC-64 | S1 | Session A checks out Coffee Mug × 1 two times | the orders hold 1 order | 15.1 |
| TC-65 | S1 | A holds Coffee Mug × 1 and Tea Pot × 2. B buys Tea Pot × 1. A checks out | 409 "not enough stock: Tea Pot" | 14.1 |
| TC-66 | S1 | The TC-65 flow | Coffee Mug still has stock 5 | 14.2 |
| TC-67 | S1 | The TC-65 flow | the cart of A still holds Coffee Mug × 1 and Tea Pot × 2 | 14.2 |
| TC-68 | S1 | The TC-65 flow | the orders of A are an empty list | 14.2 |
| TC-69 | S1 | A and B each hold Tea Pot × 2 and check out in two threads at one time | one 201 and one 409 | 14.3 |
| TC-70 | S1 | The TC-69 flow | Tea Pot has stock 0 | 14.3 |
| TC-73 | S1 | Check out Tea Pot × 2, its stock | 201, and Tea Pot has stock 0 | 14.1 |
| TC-74 | S2 | Set the stock of Coffee Mug to -1 with SQL | `IntegrityError` | 14.3 |

- **S1** (medium): the FastAPI app through `TestClient` on `shop_test`. Catches: SQL, status codes, cookies, transactions, rollback. Misses: frontend rendering.
- **S2** (medium): `seed(db)` and the models on `shop_test`. Catches: seed counts, repeat runs, constraints. Misses: HTTP.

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

## Design: Placing an Order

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

## Design: `charge(amount: Decimal) -> bool`

It goes in `backend/app/payment.py`. It is the fake payment: it calls no service and returns `True`.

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

## Full test commands

None yet. The last task runs the suites that the tasks create.

`spec.py` runs `docker compose up -d --wait db` before each verify command. Do not run it in the verify command.

# Task 8: Put a product in the cart

Spec: .specs/shop-core
Kind: behavior

_Requirements: 5.2, 5.4, 6.1, 6.2, 6.3, 8.1, 8.2_
- 8.1 Write failing tests (TC-34, TC-35, TC-36, TC-37, TC-38, TC-45, TC-46, TC-59, TC-60)
- 8.2 Add `AddLine` and `POST /cart/lines`
- 8.3 Raise the quantity of an existing line by 1
- 8.4 Refuse an unknown product with 404
- 8.5 Refuse a new quantity above stock with 409, cart unchanged
**Acceptance:** a third add of Tea Pot gives 409 and keeps quantity 2.
- _Design: Cart Routes; HTTP API; Schemas; Error Handling; TC-34; TC-35; TC-36; TC-37; TC-38; TC-45; TC-46; TC-59; TC-60_
- _Files: backend/tests/test_cart_add.py, backend/app/cart.py, backend/app/schemas.py_
- _Verify: `cd backend && .venv/bin/pytest tests/test_cart_add.py`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 8`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 8`

## Criteria

- 5.2 WHEN a cart request has a known session ID, THE backend SHALL use the cart of that session.
- 5.4 THE backend SHALL show to each guest session only its own cart and orders.
- 6.1 WHEN the shopper adds a product that is not in the cart, THE cart SHALL hold a new line for it with quantity 1.
- 6.2 WHEN the shopper adds a product that is already in the cart, THE backend SHALL raise the quantity of its line by 1.
- 6.3 IF the product ID does not exist, THEN THE backend SHALL refuse the request with HTTP status 404.
- 8.1 IF the shopper adds a product with stock 0, THEN THE backend SHALL refuse it with HTTP status 409 and leave the cart unchanged.
- 8.2 IF an add makes the quantity of a line more than the stock, THEN THE backend SHALL refuse it with HTTP status 409 and keep the old quantity.

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-34 | S1 | Add Coffee Mug to an empty cart | one line, Coffee Mug, quantity 1 | 6.1 |
| TC-35 | S1 | Add Coffee Mug two times | quantity 2 | 6.2 |
| TC-36 | S1 | Add product 9999 | 404 "product not found: 9999" | 6.3 |
| TC-37 | S1 | Add Water Jug | 409 "not enough stock: Water Jug" | 8.1 |
| TC-38 | S1 | Add Water Jug | the cart has no line | 8.1 |
| TC-45 | S1 | Add Tea Pot three times | the third add gives 409 "not enough stock: Tea Pot" | 8.2 |
| TC-46 | S1 | Add Tea Pot three times | quantity stays 2 | 8.2 |
| TC-59 | S1 | Session A adds Coffee Mug, then gets the cart | one line, Coffee Mug × 1 | 5.2 |
| TC-60 | S1 | Session A adds Coffee Mug, then session B gets the cart | no line | 5.4 |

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

## Design: Cart Routes (`backend/app/cart.py`)

Each route reads the product and the line of the guest session, writes, commits and returns `CartOut`.

| Route | New quantity | 409 when |
|-------|--------------|----------|
| Add | old quantity + 1, or 1 for a new line | new quantity > `product.stock` |
| Set | `body.quantity` | new quantity > `product.stock` |
| Remove | line deleted | — |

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

## Full test commands

None yet. The last task runs the suites that the tasks create.

`spec.py` runs `docker compose up -d --wait db` before each verify command. Do not run it in the verify command.

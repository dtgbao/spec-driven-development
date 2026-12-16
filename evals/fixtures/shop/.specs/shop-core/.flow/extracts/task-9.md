# Task 9: Change the quantity of a line

Spec: .specs/shop-core
Kind: behavior

_Requirements: 7.1, 7.2, 8.3_
- 9.1 Write failing tests (TC-39, TC-40, TC-41, TC-42, TC-43, TC-44, TC-72)
- 9.2 Add `SetQuantity` and `PATCH /cart/lines/{product_id}`
- 9.3 Refuse a quantity above stock with 409, old quantity kept
**Acceptance:** quantity 5 of Coffee Mug is accepted, and 0, 2.5 and 6 are refused.
- _Design: Cart Routes; HTTP API; Schemas; Error Handling; TC-39; TC-40; TC-41; TC-42; TC-43; TC-44; TC-72_
- _Files: backend/tests/test_cart_quantity.py, backend/app/cart.py, backend/app/schemas.py_
- _Verify: `cd backend && .venv/bin/pytest tests/test_cart_quantity.py`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 9`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 9`

## Criteria

- 7.1 WHEN the shopper sets the quantity of a line to a whole number from 1 to the stock, THE cart SHALL show that quantity.
- 7.2 IF the new quantity is less than 1 or not a whole number, THEN THE backend SHALL refuse it with HTTP status 422 and keep the old quantity.
- 8.3 IF the shopper sets the quantity of a line to more than the stock, THEN THE backend SHALL refuse it with HTTP status 409 and keep the old quantity.

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-39 | S1 | Set Coffee Mug from 1 to 3 | quantity 3 | 7.1 |
| TC-40 | S1 | Set Coffee Mug from 1 to 0 | 422 | 7.2 |
| TC-41 | S1 | Set Coffee Mug from 1 to 0 | quantity stays 1 | 7.2 |
| TC-42 | S1 | Set Coffee Mug from 1 to 2.5 | 422 | 7.2 |
| TC-43 | S1 | Set Coffee Mug from 1 to 6 | 409 "not enough stock: Coffee Mug" | 8.3 |
| TC-44 | S1 | Set Coffee Mug from 1 to 6 | quantity stays 1 | 8.3 |
| TC-72 | S1 | Set Coffee Mug from 1 to 5, its stock | quantity 5 | 7.1 |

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

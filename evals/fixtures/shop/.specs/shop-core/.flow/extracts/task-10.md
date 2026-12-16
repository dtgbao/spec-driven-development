# Task 10: Remove a line from the cart

Spec: .specs/shop-core
Kind: behavior

_Requirements: 9.1, 9.2_
- 10.1 Write failing tests (TC-47, TC-48)
- 10.2 Add `DELETE /cart/lines/{product_id}`
- 10.3 Refuse a line that is not in the cart with 404
**Acceptance:** a removed line is no longer in the cart.
- _Design: Cart Routes; Error Handling; TC-47; TC-48_
- _Files: backend/tests/test_cart_remove.py, backend/app/cart.py_
- _Verify: `cd backend && .venv/bin/pytest tests/test_cart_remove.py`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 10`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 10`

## Criteria

- 9.1 WHEN the shopper removes a line, THE cart SHALL no longer show that line.
- 9.2 IF the line is not in the cart of the session, THEN THE backend SHALL refuse the request with HTTP status 404.

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-47 | S1 | Remove Coffee Mug from a cart with Coffee Mug × 1 | no line | 9.1 |
| TC-48 | S1 | Remove Tea Pot from a cart with only Coffee Mug | 404 "line not in cart: 2" | 9.2 |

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

# Task 7: Start a guest session

Spec: .specs/shop-core
Kind: behavior

_Requirements: 5.1, 5.3_
- 7.1 Write failing tests (TC-30, TC-31, TC-32, TC-33)
- 7.2 Add the dependency `guest_session`
- 7.3 Add `CartOut`, `CartLineOut` and `GET /cart`
**Acceptance:** a cart request with no known cookie gets a new HttpOnly `session_id` and an empty cart.
- _Design: guest_session; HTTP API; Schemas; Key Decisions; TC-30; TC-31; TC-32; TC-33_
- _Files: backend/tests/test_session.py, backend/app/session.py, backend/app/cart.py, backend/app/schemas.py, backend/app/main.py_
- _Verify: `cd backend && .venv/bin/pytest tests/test_session.py`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 7`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 7`

## Criteria

- 5.1 WHEN a cart request has no session cookie, THE backend SHALL set an HTTP-only cookie with a new random session ID of 128 bits or more.
- 5.3 IF a cart request has an unknown session ID, THEN THE backend SHALL set a cookie with a new session ID and an empty cart.

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-30 | S1 | Get the cart with no cookie | a `session_id` cookie with HttpOnly | 5.1 |
| TC-31 | S1 | Get the cart with no cookie | the session ID has 43 characters, which is 256 bits | 5.1 |
| TC-32 | S1 | Get the cart with cookie "unknown" | a new `session_id` cookie that is not "unknown" | 5.3 |
| TC-33 | S1 | Get the cart with cookie "unknown" | no line | 5.3 |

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

## Design: `guest_session(request: Request, response: Response, db: Session = Depends(get_db)) -> GuestSession`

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

## Full test commands

None yet. The last task runs the suites that the tasks create.

`spec.py` runs `docker compose up -d --wait db` before each verify command. Do not run it in the verify command.

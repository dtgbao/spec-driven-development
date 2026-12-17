# API standards

Routes, schemas and the API client between the FastAPI backend and the Next.js frontend. For errors read error-handling.md. For queries read data-access.md.

| ID | Impact | Rule |
|---|---|---|
| `api-money-string` | CRITICAL | Send money as a string with two decimals, and compute with integer cents in the frontend |
| `api-guest-session-dependency` | HIGH | Take the shopper from the `guest_session` dependency and scope each query to `guest.id` |
| `api-status-codes` | HIGH | Use 404 for a missing row, 409 for a state conflict, 402 for a refused payment, and let Pydantic make the 422 |
| `api-input-in-schema` | HIGH | Put the input constraints in the Pydantic schema, not in the route |
| `api-one-origin` | HIGH | Call the backend through the `api()` client, which uses the `/api` rewrite in the browser |
| `api-response-model` | MEDIUM | Declare `response_model` with an `*Out` schema from `schemas.py` on each route |
| `api-cart-returns-cart` | MEDIUM | Return the whole `CartOut` from each cart route |
| `api-snake-case-keys` | MEDIUM | Keep the snake_case keys of the schemas in the TypeScript types |

## `api-money-string`: Send money as a string with two decimals, and compute with integer cents in the frontend

**Impact:** CRITICAL. A float price gives wrong totals: 0.10 plus 0.20 is not 0.30. A wrong total is a wrong charge.

**Evidence:** `backend/app/schemas.py:7`, `frontend/lib/money.ts:1-8`, `.specs/shop-core/design.md:15`, https://pydantic.dev/docs/validation/2.11/concepts/serialization/

**Incorrect (a float loses cents, and a bare Decimal is sent as a different JSON form):**

```ts
const total = products.reduce((sum, p) => sum + Number(p.price) * p.quantity, 0);
```

**Correct (the schema sends "12.50", and the frontend converts it to cents before it adds):**

```python
Money = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]
```

```ts
export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
// show it with formatUsd(cents)
```

## `api-guest-session-dependency`: Take the shopper from the `guest_session` dependency and scope each query to `guest.id`

**Impact:** HIGH. A route that reads the cookie itself, or that skips the `guest.id` filter, shows the cart or the orders of one shopper to another.

**Evidence:** `backend/app/orders.py:14-18`, `backend/app/session.py:10-18`, `backend/tests/test_cart_add.py:61-64`

**Incorrect (the route reads the cookie and the query has no session filter):**

```python
@router.get("/orders")
def list_orders(request: Request, db: Session = Depends(get_db)):
    return db.scalars(select(Order)).all()
```

**Correct (the dependency makes or finds the session, and the query filters on it):**

```python
@router.get("/orders", response_model=list[OrderOut])
def list_orders(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    orders = db.scalars(select(Order).where(Order.session_id == guest.id)).all()
```

## `api-status-codes`: Use 404 for a missing row, 409 for a state conflict, 402 for a refused payment, and let Pydantic make the 422

**Impact:** HIGH. The frontend and the tests read the code: 409 shows the stock message, 422 shows the field errors. A wrong code breaks both.

**Evidence:** `backend/app/cart.py:38-39`, `backend/app/checkout.py:16`, `backend/app/checkout.py:47-49`, `.specs/shop-core/design.md:109-118`, https://fastapi.tiangolo.com/tutorial/response-status-code/

**Incorrect (400 for a stock conflict, and a hand-made 422):**

```python
if quantity > product.stock:
    raise HTTPException(400, "not enough stock")
if quantity < 1:
    raise HTTPException(422, "bad quantity")
```

**Correct (409 for the conflict, a schema constraint for the 422, and 201 only for the checkout):**

```python
if quantity > product.stock:
    raise HTTPException(409, f"not enough stock: {product.name}")

@router.post("/checkout", response_model=OrderOut, status_code=201)
```

## `api-input-in-schema`: Put the input constraints in the Pydantic schema, not in the route

**Impact:** HIGH. A check in the route can be forgotten on the next route. The schema gives the 422 and names the field in `loc`, which the tests and the form read.

**Evidence:** `backend/app/schemas.py:9`, `backend/app/schemas.py:38`, `backend/tests/test_checkout.py:57-61`, https://pydantic.dev/docs/validation/2.11/api/pydantic/types/

**Incorrect (the route checks the field):**

```python
def checkout(address: dict, ...):
    if not address["city"].strip():
        raise HTTPException(422, "city is empty")
```

**Correct (the schema trims, and bounds the text and the number):**

```python
Field100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

class SetQuantity(BaseModel):
    quantity: int = Field(ge=1)
```

## `api-one-origin`: Call the backend through the `api()` client, which uses the `/api` rewrite in the browser

**Impact:** HIGH. A browser call to port 8000 is a second origin: it needs CORS with credentials, and the cookie is no longer first-party. The design rejected that.

**Evidence:** `frontend/next.config.ts:3-6`, `frontend/lib/api.ts:12-25`, `.specs/shop-core/design.md:11`, `.specs/shop-core/design.md:88-99`, https://nextjs.org/docs/15/app/api-reference/config/next-config-js/rewrites

**Incorrect (a direct call to the backend, and a CORS setup to make it work):**

```ts
fetch("http://localhost:8000/cart", { credentials: "include" });
```

**Correct (one client: the browser uses `/api`, the server uses `BACKEND_URL`):**

```ts
function baseUrl(): string {
  return typeof window === "undefined" ? (process.env.BACKEND_URL ?? "http://localhost:8000") : "/api";
}
const cart = await api<Cart>("/cart");
```

The backend routes have no `/api` prefix. The rewrite adds and removes it.

## `api-response-model`: Declare `response_model` with an `*Out` schema from `schemas.py` on each route

**Impact:** MEDIUM. A route that returns an ORM object or a dict has no fixed shape, and the Money string form is lost.

**Evidence:** `backend/app/catalog.py:27`, `backend/app/schemas.py:12-60`, https://fastapi.tiangolo.com/tutorial/response-model/

**Incorrect (an ORM object leaves the route):**

```python
@router.get("/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    return db.get(Product, product_id)
```

**Correct (the decorator names the schema, and the route builds it):**

```python
@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    row = db.execute(product_query().where(Product.id == product_id)).first()
    ...
    return to_out(*row)
```

Schemas for a response end in `Out`. Schemas for a request have no suffix (`AddLine`, `SetQuantity`, `ShippingAddress`). The FastAPI docs also allow a return type annotation. `response_model` takes priority when both exist. This repository uses `response_model` on all 8 routes.

## `api-cart-returns-cart`: Return the whole `CartOut` from each cart route

**Impact:** MEDIUM. The cart page replaces its state with the response. A route that returns less forces a second request.

**Evidence:** `backend/app/cart.py:26-75`, `frontend/app/cart/page.tsx:16-23`

**Incorrect (a status body that the page cannot show):**

```python
@router.delete("/cart/lines/{product_id}")
def remove_line(...):
    db.delete(line)
    db.commit()
    return {"ok": True}
```

**Correct (add, set and remove all end with the new cart):**

```python
    db.delete(line)
    db.commit()
    return cart_out(db, guest.id)
```

## `api-snake-case-keys`: Keep the snake_case keys of the schemas in the TypeScript types

**Impact:** MEDIUM. A renamed key (`productId`) needs a mapping layer on each call and breaks when a field is added.

**Evidence:** `frontend/lib/types.ts:10-16`, `.specs/shop-core/design.md:199`

**Incorrect (camelCase keys that the API does not send):**

```ts
export type CartLine = { productId: number; unitPrice: string; quantity: number };
```

**Correct (the type has the keys of `CartLineOut`):**

```ts
export type CartLine = {
  product_id: number;
  name: string;
  unit_price: string;
  quantity: number;
  stock: number;
};
```

# API standards

Routes, schemas and status codes of the FastAPI backend. Error text is in `error-handling.md`. Queries are in `data-access.md`.

| ID | Impact | Rule |
|---|---|---|
| `api-money-string` | CRITICAL | Send each money value as a string with two decimals. Use the `Money` type. Never use `float`. |
| `api-missing-line-404` | HIGH | When a route reads a row by a path ID, return 404 if the row is missing. |
| `api-response-model` | HIGH | Give each route a `response_model` with an `...Out` schema. Never return an ORM object. |
| `api-status-codes` | HIGH | Use 404 for an unknown ID, 409 for a state conflict, 402 for a refused payment, 201 for a new order. Leave 422 to Pydantic. |
| `api-explicit-order` | MEDIUM | Give each list query an `order_by` with a unique tie-break. |
| `api-cart-returns-cart` | MEDIUM | Make each cart route return the full `CartOut`. |

## `api-money-string`: Send each money value as a string with two decimals. Use the `Money` type. Never use `float`.

**Impact:** CRITICAL. A JSON number is a float in JavaScript. The frontend parses the string into cents, so the string must be exact.
**Evidence:** `backend/app/schemas.py:7`, `backend/app/schemas.py:13-17`

**Incorrect (float):**

```python
class ProductOut(BaseModel):
    price: float
```

**Correct (`Money`, a `Decimal` that serializes as `"12.50"`):**

```python
Money = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]

class ProductOut(BaseModel):
    price: Money
```

## `api-missing-line-404`: When a route reads a row by a path ID, return 404 if the row is missing.

**Impact:** HIGH. `set_quantity` reads `db.get(CartLine, ...)` and `db.get(Product, ...)` and uses the result with no check. A missing row gives a 500 with an `AttributeError`.
**Evidence:** `backend/app/cart.py:70-72`, `backend/app/cart.py:55-60`, `.specs/shop-core/design.md:271`

**Incorrect (no guard, as `set_quantity` is today):**

```python
line = db.get(CartLine, (guest.id, product_id))
product = db.get(Product, product_id)
if body.quantity > product.stock:
    raise HTTPException(409, f"not enough stock: {product.name}")
line.quantity = body.quantity
```

**Correct (guard, as `remove_line` does):**

```python
line = db.get(CartLine, (guest.id, product_id))
if line is None:
    raise HTTPException(404, f"line not in cart: {product_id}")
```

## `api-response-model`: Give each route a `response_model` with an `...Out` schema. Never return an ORM object.

**Impact:** HIGH. The schema fixes the public shape and runs the `Money` serializer. Without it, a model change leaks columns.
**Evidence:** `backend/app/cart.py:26`, `backend/app/catalog.py:27`, `backend/app/checkout.py:16`

**Incorrect (ORM object returned, no schema):**

```python
@router.get("/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    return db.get(Product, product_id)
```

**Correct (schema declared, a mapper function builds it):**

```python
@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    row = db.execute(product_query().where(Product.id == product_id)).first()
    if row is None:
        raise HTTPException(404, f"product not found: {product_id}")
    return to_out(*row)
```

## `api-status-codes`: Use 404 for an unknown ID, 409 for a state conflict, 402 for a refused payment, 201 for a new order. Leave 422 to Pydantic.

**Impact:** HIGH. The tests and the frontend branch on the code. A different code changes the page behavior.
**Evidence:** `backend/app/cart.py:35`, `backend/app/cart.py:39`, `backend/app/checkout.py:32`, `backend/app/checkout.py:49`, `backend/app/checkout.py:16`

**Incorrect (400 for all):**

```python
raise HTTPException(400, "cart is empty")
```

**Correct (the code names the kind):**

```python
raise HTTPException(409, "cart is empty")           # state conflict
raise HTTPException(402, "payment failed")          # payment refused
raise HTTPException(404, f"product not found: {id}")  # unknown ID
```

## `api-explicit-order`: Give each list query an `order_by` with a unique tie-break.

**Impact:** MEDIUM. Postgres gives no order without `ORDER BY`. Tests and pages then change with the plan.
**Evidence:** `backend/app/catalog.py:29`, `backend/app/orders.py:18`, `backend/app/cart.py:16`

**Incorrect (no order):**

```python
select(Order).where(Order.session_id == guest.id)
```

**Correct (order and a tie-break):**

```python
select(Order).where(Order.session_id == guest.id).order_by(Order.created_at.desc(), Order.id.desc())
```

## `api-cart-returns-cart`: Make each cart route return the full `CartOut`.

**Impact:** MEDIUM. The page replaces its state with the response. A partial body forces a second request.
**Evidence:** `backend/app/cart.py:9-23`, `backend/app/cart.py:44-45`, `backend/app/cart.py:74-75`

**Incorrect (empty body or one line):**

```python
db.delete(line)
db.commit()
return {"ok": True}
```

**Correct (rebuild `CartOut` after the write):**

```python
db.delete(line)
db.commit()
return cart_out(db, guest.id)
```

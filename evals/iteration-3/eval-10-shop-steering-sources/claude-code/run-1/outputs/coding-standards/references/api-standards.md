# API standards

The request and response form of the FastAPI routes in `backend/app/`.
Read [be error handling](backend/error-handling.md) for 404 and rollback, and [security-policies](security-policies.md) for the session.

Applies to: `backend/app/**/*.py`

| ID | Impact | Rule |
|---|---|---|
| `api-money-string` | CRITICAL | Send money as a decimal string with two places through the `Money` type, never as a float |
| `api-response-model` | HIGH | Declare `response_model=` with a Pydantic `*Out` schema on each route, and build the schema explicitly |
| `api-validate-in-schema` | HIGH | Put input limits in the Pydantic schema, so bad input gets a 422 before the route runs |
| `api-error-detail-text` | HIGH | Raise `HTTPException(status, "<what>: <detail>")` with 404 for a missing row, 409 for a conflict and 402 for a refused payment |
| `api-session-dependency` | HIGH | Read the guest through `Depends(guest_session)`, and never read the cookie in a route |
| `api-mutation-returns-state` | MEDIUM | Return the full updated `CartOut` from each cart mutation |
| `api-depends-default-form` | MEDIUM | Declare a dependency in the default-value form `db: Session = Depends(get_db)` |

## `api-money-string`: Send money as a decimal string with two places through the `Money` type, never as a float (CRITICAL)

- A float in JSON loses cents. The frontend then adds up wrong totals.
- The frontend parses the string to integer cents.

**Incorrect (a float field):**

```python
class ProductOut(BaseModel):
    price: float
```

**Correct (`backend/app/schemas.py`):**

```python
Money = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]

class ProductOut(BaseModel):
    price: Money
```

## `api-response-model`: Declare `response_model=` with a Pydantic `*Out` schema on each route, and build the schema explicitly (HIGH)

- Returning an ORM row sends every column, and a new column leaks with no review.
- The `*Out` schema limits and filters the output.
- A route that creates a record also sets `status_code=201`.

**Incorrect (an ORM row as output):**

```python
@router.get("/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    return db.get(Product, product_id)
```

**Correct (`backend/app/catalog.py`, `backend/app/checkout.py`):**

```python
@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    ...
    return to_out(*row)

@router.post("/checkout", response_model=OrderOut, status_code=201)
```

## `api-validate-in-schema`: Put input limits in the Pydantic schema, so bad input gets a 422 before the route runs (HIGH)

- A check inside the route can be missed by the next route.
- The 422 body names the field in `loc`, and the frontend shows that message.

**Incorrect (a check in the route):**

```python
if not address.city.strip():
    raise HTTPException(400, "city is empty")
```

**Correct (`backend/app/schemas.py`):**

```python
Field100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

class SetQuantity(BaseModel):
    quantity: int = Field(ge=1)
```

## `api-error-detail-text`: Raise `HTTPException(status, "<what>: <detail>")` with 404 for a missing row, 409 for a conflict and 402 for a refused payment (HIGH)

- The body is FastAPI's `{"detail": ...}`. The frontend shows `detail` to the user.
- The tests compare the exact text, so keep it lowercase with a colon.
- 409 is for a state that blocks the request, such as stock or an empty cart.

**Incorrect (a custom body, a vague text):**

```python
return JSONResponse({"error": "Bad request"}, status_code=400)
```

**Correct (`backend/app/cart.py`, `backend/app/checkout.py`):**

```python
raise HTTPException(404, f"product not found: {body.product_id}")
raise HTTPException(409, f"not enough stock: {product.name}")
raise HTTPException(402, "payment failed")
```

## `api-session-dependency`: Read the guest through `Depends(guest_session)`, and never read the cookie in a route (HIGH)

- The dependency creates the session and sets the cookie when the guest is new.
- A route that reads the cookie itself skips that step.

**Incorrect (the cookie read in the route):**

```python
sid = request.cookies.get("session_id")
```

**Correct (`backend/app/cart.py`):**

```python
@router.get("/cart", response_model=CartOut)
def get_cart(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    return cart_out(db, guest.id)
```

## `api-mutation-returns-state`: Return the full updated `CartOut` from each cart mutation (MEDIUM)

- The page then replaces its cart with the response, with no second request.
- The response also carries the new `stock` limit of each line.

**Incorrect (an empty body):**

```python
@router.delete("/cart/lines/{product_id}", status_code=204)
```

**Correct (`backend/app/cart.py`):**

```python
@router.delete("/cart/lines/{product_id}", response_model=CartOut)
...
    db.commit()
    return cart_out(db, guest.id)
```

## `api-depends-default-form`: Declare a dependency in the default-value form `db: Session = Depends(get_db)` (MEDIUM)

- All routes use this form, so a file never mixes two forms.
- The FastAPI docs prefer `Annotated` but still support this form. The team kept the form of the code.

**Incorrect (a second form in the same file):**

```python
def get_cart(db: Annotated[Session, Depends(get_db)]): ...
```

**Correct (`backend/app/orders.py`):**

```python
def list_orders(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
```

## Reference

- FastAPI, Response Model: https://fastapi.tiangolo.com/tutorial/response-model/
- FastAPI, Handling Errors: https://fastapi.tiangolo.com/tutorial/handling-errors/
- FastAPI, Response Status Code: https://fastapi.tiangolo.com/tutorial/response-status-code/
- FastAPI, Dependencies (the `Annotated` form is preferred, the old form is supported): https://fastapi.tiangolo.com/tutorial/dependencies/
- Pydantic 2.11, `StringConstraints`: https://pydantic.dev/docs/validation/2.11/api/pydantic/types/
- Pydantic 2.11, `PlainSerializer`: https://pydantic.dev/docs/validation/2.11/api/pydantic/functional_serializers/
- Pydantic 2.11, Fields: https://pydantic.dev/docs/validation/2.11/concepts/fields/

# API standards

Routes, schemas and status codes of the FastAPI backend. The error text is in `error-handling.md`. The guest session of each route is in `security-policies.md`.

| ID | Impact | Rule |
|---|---|---|
| `api-money-string` | CRITICAL | Send each money amount as a two-decimal string with the Money type |
| `api-status-codes` | HIGH | Use 404, 409, 402 and 422 for the four kinds of refusal |
| `api-response-model` | HIGH | Declare response_model and return the full new state of the resource |
| `api-validate-in-schema` | HIGH | Validate request bodies in Pydantic schemas, not in the route |
| `api-explicit-order` | MEDIUM | Give every list query an explicit order_by |

## `api-money-string`: Send each money amount as a two-decimal string with the Money type

**Impact:** CRITICAL. A JSON number is a float in the browser, and 0.10 plus 0.20 is not 0.30. The frontend parses the string into integer cents.

**Incorrect (a float in the response schema):**

```python
class ProductOut(BaseModel):
    id: int
    price: float
```

**Correct (`Money` serializes a `Decimal` as "12.50"):**

```python
Money = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]


class ProductOut(BaseModel):
    id: int
    name: str
    price: Money
```

## `api-status-codes`: Use 404, 409, 402 and 422 for the four kinds of refusal

**Impact:** HIGH. The frontend and the tests tell the cases apart by status: a missing thing is 404, a clash with the state of the shop is 409, a refused payment is 402, bad input is 422 (Pydantic). A success is 200 with the new state, and 201 for checkout.

**Incorrect (400 for every refusal):**

```python
if product is None:
    raise HTTPException(400, "bad product")
if quantity > product.stock:
    raise HTTPException(400, "bad quantity")
```

**Correct (each cause has its own status):**

```python
if product is None:
    raise HTTPException(404, f"product not found: {body.product_id}")
...
if quantity > product.stock:
    raise HTTPException(409, f"not enough stock: {product.name}")
```

## `api-response-model`: Declare response_model and return the full new state of the resource

**Impact:** HIGH. `response_model` filters the output to the schema, so an ORM field never leaks. A cart route returns the whole `CartOut`, so the page replaces its state with the answer.

**Incorrect (an ad-hoc dict, so the page must refetch):**

```python
@router.post("/cart/lines")
def add_line(body: AddLine, ...):
    ...
    db.commit()
    return {"ok": True}
```

**Correct (a schema, and the new cart as the answer):**

```python
@router.post("/cart/lines", response_model=CartOut)
def add_line(body: AddLine, guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    ...
    db.commit()
    return cart_out(db, guest.id)
```

## `api-validate-in-schema`: Validate request bodies in Pydantic schemas, not in the route

**Impact:** HIGH. A schema gives the 422 and names the field in `loc`, which the tests and the checkout page rely on. A hand-written check gives a second error shape.

**Incorrect (a manual check in the route):**

```python
if not address.city.strip():
    raise HTTPException(400, "city is required")
```

**Correct (the schema trims and bounds each field):**

```python
Field100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ShippingAddress(BaseModel):
    full_name: Field100
    city: Field100
```

## `api-explicit-order`: Give every list query an explicit order_by

**Impact:** MEDIUM. Without `order_by`, Postgres returns rows in any order, and the tests and the pages need a stable one. Products sort by `id`, cart lines by `product_id`, orders by `created_at` then `id`, newest first.

**Incorrect (no order):**

```python
orders = db.scalars(select(Order).where(Order.session_id == guest.id)).all()
```

**Correct (a full order, with the `id` as tie-break):**

```python
orders = db.scalars(
    select(Order)
    .where(Order.session_id == guest.id)
    .order_by(Order.created_at.desc(), Order.id.desc())
).all()
```

## Reference

- FastAPI, response model: https://fastapi.tiangolo.com/tutorial/response-model/
- FastAPI, handling errors: https://fastapi.tiangolo.com/tutorial/handling-errors/
- Pydantic 2.11, StringConstraints: https://pydantic.dev/docs/validation/2.11/api/pydantic/types/
- Pydantic 2.11, PlainSerializer: https://pydantic.dev/docs/validation/2.11/api/pydantic/functional_serializers/

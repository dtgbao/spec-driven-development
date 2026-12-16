# Error handling

Error text, rollback and how the frontend shows an error. Status codes are in `api-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `err-rollback-before-raise` | HIGH | In a write with many steps, call `db.rollback()` before you raise an `HTTPException`. |
| `err-catch-apierror-only` | HIGH | In a client component, catch `ApiError` only. Rethrow every other error. |
| `err-detail-message` | MEDIUM | Raise `HTTPException(status, "<lowercase text>: <name or id>")`. Send no other error body. |
| `err-describe-detail` | MEDIUM | Show `detail` as text. A string shows as is. A list of Pydantic errors shows as the joined `msg` values. |

## `err-rollback-before-raise`: In a write with many steps, call `db.rollback()` before you raise an `HTTPException`.

**Impact:** HIGH. A refused checkout line must undo the stock cut of the lines before it. It must also free the row lock.
**Evidence:** `backend/app/checkout.py:30-32`, `backend/app/checkout.py:42-44`, `backend/app/checkout.py:47-49`

**Incorrect (raise with earlier writes pending):**

```python
if result.rowcount == 0:
    raise HTTPException(409, f"not enough stock: {name}")
```

**Correct (rollback, then raise):**

```python
if result.rowcount == 0:
    db.rollback()
    raise HTTPException(409, f"not enough stock: {name}")
```

## `err-catch-apierror-only`: In a client component, catch `ApiError` only. Rethrow every other error.

**Impact:** HIGH. A catch-all hides real bugs as a message on the page. An unexpected error must reach the Next.js error boundary.
**Evidence:** user, 2026-12-16; `frontend/components/AddToCartButton.tsx:15-18`, `frontend/app/checkout/page.tsx:23-26`

**Incorrect (cast, every error shown; or no catch at all):**

```tsx
api<Cart>("/cart").then(setCart, (e) => setError(String(e.detail ?? e.message)));
```

```tsx
api<Order[]>("/orders").then(setOrders);
```

**Correct (`ApiError` shown, the rest rethrown):**

```tsx
} catch (e) {
  if (e instanceof ApiError) setError(describe(e.detail));
  else throw e;
}
```

## `err-detail-message`: Raise `HTTPException(status, "<lowercase text>: <name or id>")`. Send no other error body.

**Impact:** MEDIUM. The frontend and the tests read `detail`. A different body shape breaks both.
**Evidence:** `backend/app/cart.py:35`, `backend/app/cart.py:39`, `backend/app/cart.py:72`, `backend/tests/test_cart_add.py:24-28`

**Incorrect (custom body):**

```python
raise HTTPException(404, {"error": "NOT_FOUND", "id": body.product_id})
```

**Correct (lowercase text, then a colon and the name or ID):**

```python
raise HTTPException(404, f"product not found: {body.product_id}")
raise HTTPException(409, f"not enough stock: {product.name}")
```

## `err-describe-detail`: Show `detail` as text. A string shows as is. A list of Pydantic errors shows as the joined `msg` values.

**Impact:** MEDIUM. FastAPI sends `detail` as a string for our errors and as a list for a 422. `String(list)` shows `[object Object]`.
**Evidence:** `frontend/app/checkout/page.tsx:8-12`

**Incorrect (string conversion of any shape):**

```tsx
setError(String(e.detail));
```

**Correct (handle each shape):**

```tsx
function describe(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join(", ");
  return "Checkout failed";
}
```

## Open

- Logging: the code has no logger. The team did not set what to log at each level.
- Retries: none. Payment is a fake that always returns `True`.

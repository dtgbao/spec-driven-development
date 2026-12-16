# Error handling

How the backend raises an error and how the frontend catches and shows it. For the status codes read api-standards.md. For transactions read data-access.md.

| ID | Impact | Rule |
|---|---|---|
| `err-missing-row-404` | HIGH | Return 404 when a looked-up row is missing, before you use it |
| `err-http-exception-detail` | HIGH | Raise `HTTPException` with a plain lowercase message and add no custom error body |
| `err-rollback-before-raise` | HIGH | Roll back before you raise, once a request has written |
| `err-api-error-instanceof` | HIGH | Catch `ApiError` with `instanceof`, show its detail, and rethrow any other error |
| `err-product-not-found-null` | MEDIUM | Turn a 404 or 422 for a product into `null`, then call `notFound()` |

## `err-missing-row-404`: Return 404 when a looked-up row is missing, before you use it

**Impact:** HIGH. `db.get` returns `None` for a missing row. The next line then raises `AttributeError`, and the shopper gets a 500 where the design says 404.

**Evidence:** `backend/app/cart.py:55-59`, `backend/app/cart.py:34-35`, `backend/app/cart.py:70-72`, `.specs/shop-core/design.md:115`, user, 2026-12-16, https://fastapi.tiangolo.com/tutorial/handling-errors/

**Incorrect (`set_quantity` today: `product` and `line` can be `None`):**

```python
line = db.get(CartLine, (guest.id, product_id))
product = db.get(Product, product_id)
if body.quantity > product.stock:
    raise HTTPException(409, f"not enough stock: {product.name}")
line.quantity = body.quantity
```

**Correct (the form of `add_line` and `remove_line`):**

```python
line = db.get(CartLine, (guest.id, product_id))
if line is None:
    raise HTTPException(404, f"line not in cart: {product_id}")
```

The tests have no case for this route, so no test fails today. Add one when you fix it.

## `err-http-exception-detail`: Raise `HTTPException` with a plain lowercase message and add no custom error body

**Impact:** HIGH. The frontend shows `detail` as it is, and the tests compare the whole body. A second error form needs a second reader on each side.

**Evidence:** `backend/app/catalog.py:39`, `backend/app/cart.py:39`, `backend/tests/test_cart_add.py:27`, `.specs/shop-core/design.md:288`, https://fastapi.tiangolo.com/tutorial/handling-errors/

**Incorrect (a custom body, and a message with no value in it):**

```python
return JSONResponse({"error": "Not Found"}, status_code=404)
```

**Correct (`"<what happened>: <the name or the ID>"`, so the body is `{"detail": ...}`):**

```python
raise HTTPException(404, f"product not found: {product_id}")
raise HTTPException(409, f"not enough stock: {product.name}")
```

## `err-rollback-before-raise`: Roll back before you raise, once a request has written

**Impact:** HIGH. Checkout lowers the stock of line 1 before it finds that line 2 is short. Without the rollback, the stock of line 1 stays lowered.

**Evidence:** `backend/app/checkout.py:31`, `backend/app/checkout.py:42-44`, `backend/app/checkout.py:47-49`, `.specs/shop-core/design.md:236`, https://docs.sqlalchemy.org/en/20/orm/session_basics.html

**Incorrect (raise with the stock update still pending):**

```python
if result.rowcount == 0:
    raise HTTPException(409, f"not enough stock: {name}")
```

**Correct (undo first, then refuse):**

```python
if result.rowcount == 0:
    db.rollback()
    raise HTTPException(409, f"not enough stock: {name}")
```

## `err-api-error-instanceof`: Catch `ApiError` with `instanceof`, show its detail, and rethrow any other error

**Impact:** HIGH. A cast like `(e as Error).message` shows a `TypeError` of your own code as a message on screen and hides the bug.

**Evidence:** `frontend/app/checkout/page.tsx:9-13`, `frontend/app/checkout/page.tsx:24-25`, `frontend/components/AddToCartButton.tsx:16-17`, `frontend/lib/api.ts:3-10`, user, 2026-12-16

**Incorrect (`cart/page.tsx` today: a cast, no check):**

```tsx
} catch (e) {
  setError(String((e as { detail?: unknown; message: string }).detail ?? (e as Error).message));
}
```

**Correct (clear the error first, then check the class, and rethrow the rest):**

```tsx
try {
  setError(null);
  setOrder(await api<Order>("/checkout", { method: "POST", body: JSON.stringify(address) }));
} catch (e) {
  if (e instanceof ApiError) setError(describe(e.detail));
  else throw e;
}
```

`detail` is a string for a 404 or a 409, and a list for a 422. `describe()` in `checkout/page.tsx` handles both. `orders/page.tsx` has no error handling yet. See `## Open`.

## `err-product-not-found-null`: Turn a 404 or 422 for a product into `null`, then call `notFound()`

**Impact:** MEDIUM. The ID in the URL is a string. `/products/abc` gives a 422 from the backend, and the shopper must see "Product not found", not an error page.

**Evidence:** `frontend/lib/api.ts:27-34`, `frontend/app/products/[id]/page.tsx:8-9`, https://nextjs.org/docs/15/app/api-reference/functions/not-found

**Incorrect (let the error reach the shopper):**

```tsx
const product = await api<Product>(`/products/${id}`);
```

**Correct (only these two statuses mean "not found", and anything else is thrown):**

```ts
if (error instanceof ApiError && (error.status === 404 || error.status === 422)) return null;
throw error;
```

```tsx
const product = await getProduct(id);
if (product === null) notFound();
```

## Open

- Logging: the repository has no logger. No rule says what to log at each level. Ask the user before you add one.

# Error handling

How the backend refuses a request and how the frontend shows the refusal. The status codes are in `api-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `err-detail-message` | HIGH | Refuse with HTTPException(status, "<what>: <identifier>") in lowercase, and add no error envelope |
| `err-catch-api-error` | HIGH | Catch ApiError to show its detail, and rethrow any other error |
| `err-detail-string-or-list` | MEDIUM | Handle detail as a string or as a list of validation errors |
| `err-inline-message` | MEDIUM | Show a refusal inline in red text above the content, not in an alert |

## `err-detail-message`: Refuse with HTTPException(status, "<what>: <identifier>") in lowercase, and add no error envelope

**Impact:** HIGH. FastAPI sends `{"detail": ...}`. The frontend shows `detail` to the shopper as it is, and the tests assert the exact text, for example `not enough stock: Tea Pot`. A second error shape would need a second parser.

**Incorrect (a custom envelope and a vague text):**

```python
return JSONResponse(status_code=409, content={"error": {"code": "STOCK", "message": "Not enough!"}})
```

**Correct (the detail names the thing):**

```python
raise HTTPException(404, f"product not found: {product_id}")
raise HTTPException(404, f"line not in cart: {product_id}")
raise HTTPException(409, f"not enough stock: {product.name}")
raise HTTPException(409, "cart is empty")
```

## `err-catch-api-error`: Catch ApiError to show its detail, and rethrow any other error

**Impact:** HIGH. `ApiError` is a refusal that the backend meant, and the shopper can read its detail. Another error is a bug or a network fault, and swallowing it hides it.

**Incorrect (every error swallowed or shown as `[object Object]`):**

```tsx
try {
  setOrder(await api<Order>("/checkout", { method: "POST", body: JSON.stringify(address) }));
} catch (e) {
  setError(String(e));
}
```

**Correct (only `ApiError` is handled):**

```tsx
} catch (e) {
  if (e instanceof ApiError) setError(describe(e.detail));
  else throw e;
}
```

## `err-detail-string-or-list`: Handle detail as a string or as a list of validation errors

**Impact:** MEDIUM. An `HTTPException` gives a string. A 422 from Pydantic gives a list of objects with `msg` and `loc`. `describe` in the checkout page maps both to one line.

**Incorrect (a list printed as a string):**

```tsx
setError(String(e.detail));
```

**Correct (both shapes):**

```tsx
function describe(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join(", ");
  return "Checkout failed";
}
```

## `err-inline-message`: Show a refusal inline in red text above the content, not in an alert

**Impact:** MEDIUM. The shopper reads the backend text next to the form or the cart, and a test can find it as normal text.

**Incorrect (a blocking dialog):**

```tsx
alert(describe(e.detail));
```

**Correct (a paragraph in state):**

```tsx
{error && <p className="text-red-600">{error}</p>}
<CheckoutForm onSubmit={submit} />
```

## Reference

- FastAPI, handling errors: https://fastapi.tiangolo.com/tutorial/handling-errors/

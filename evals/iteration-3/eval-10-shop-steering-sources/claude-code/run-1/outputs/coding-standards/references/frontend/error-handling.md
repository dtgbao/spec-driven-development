# Frontend error handling

How pages and components handle an error from the backend.
Read [state-management](../state-management.md) for the `api()` helper that throws `ApiError`.

Applies to: `frontend/app/**/*.tsx`, `frontend/components/**/*.tsx`, `frontend/lib/api.ts`

| ID | Impact | Rule |
|---|---|---|
| `fe-err-api-error-instanceof` | HIGH | Catch `ApiError` with `instanceof`, show its message, and rethrow every other error |
| `fe-err-detail-list` | MEDIUM | Show a string `detail` as it is, and join the `msg` of each item when `detail` is a list |

## `fe-err-api-error-instanceof`: Catch `ApiError` with `instanceof`, show its message, and rethrow every other error (HIGH)

- A cast such as `(e as {...}).detail` hides a code bug as a user message.
- An effect that has no rejection handler leaves the page blank when the request fails.
- A 422 has a list as `detail`, so `String(e.detail)` shows "[object Object]".

**Incorrect (an untyped cast, or no handler):**

```tsx
api<Order[]>("/orders").then(setOrders);
setError(String((e as { detail?: unknown }).detail ?? (e as Error).message));
```

**Correct (`frontend/components/AddToCartButton.tsx`):**

```tsx
try {
  await api<Cart>("/cart/lines", { method: "POST", body: JSON.stringify({ product_id: productId }) });
  setMessage("Added to cart");
} catch (e) {
  if (e instanceof ApiError) setMessage(typeof e.detail === "string" ? e.detail : e.message);
  else throw e;
}
```

## `fe-err-detail-list`: Show a string `detail` as it is, and join the `msg` of each item when `detail` is a list (MEDIUM)

- FastAPI sends a string `detail` for `HTTPException` and a list for a 422.
- The checkout page shows both kinds above its form.

**Incorrect (the list is cast to a string):**

```tsx
setError(String(e.detail));
```

**Correct (`frontend/app/checkout/page.tsx`):**

```tsx
function describe(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join(", ");
  return "Checkout failed";
}
```

# State management

Where server data comes from and how a page keeps it.
Read [rendering](rendering.md) for the server and client split, and [fe error handling](frontend/error-handling.md) for failed requests.

Applies to: `frontend/app/**/*.tsx`, `frontend/lib/api.ts`

| ID | Impact | Rule |
|---|---|---|
| `state-session-data-in-client` | HIGH | Fetch the cart and the orders in client components through `/api`, and fetch the catalog in server components |
| `state-use-api-helper` | HIGH | Call the backend only through `api()` in `lib/api.ts` |
| `state-replace-from-response` | MEDIUM | After a cart change, replace the state with the `Cart` that the backend returned |

## `state-session-data-in-client`: Fetch the cart and the orders in client components through `/api`, and fetch the catalog in server components (HIGH)

- Only the browser holds the guest cookie. A fetch from the server sends none.
- A server fetch of `/cart` would make a new empty session on each request.
- The catalog and product pages need no session, so they stay server components.

**Incorrect (a server page reads the cart):**

```tsx
export default async function CartPage() {
  const cart = await api<Cart>("/cart");
  ...
}
```

**Correct (`frontend/app/cart/page.tsx`):**

```tsx
"use client";

useEffect(() => {
  api<Cart>("/cart").then(setCart, ...);
}, []);
```

## `state-use-api-helper`: Call the backend only through `api()` in `lib/api.ts` (HIGH)

- `api()` picks the base URL for the server or the browser, and sets the JSON header.
- It also throws `ApiError`, which the pages check.
- A raw `fetch` skips all three.

**Incorrect (a raw fetch):**

```tsx
const response = await fetch("/api/cart");
```

**Correct (`frontend/lib/api.ts` in use):**

```tsx
const orders = await api<Order[]>("/orders");
```

## `state-replace-from-response`: After a cart change, replace the state with the `Cart` that the backend returned (MEDIUM)

- The backend owns the stock limits, and it returns the whole cart.
- A hand edit of the lines can disagree with the server.

**Incorrect (an edit by hand):**

```tsx
setCart({ lines: cart.lines.filter((l) => l.product_id !== id) });
```

**Correct (`frontend/app/cart/page.tsx`):**

```tsx
async function change(request: Promise<Cart>) {
  try {
    setError(null);
    setCart(await request);
  } catch (e) {
    ...
  }
}
```

## Reference

- Next.js 15, Fetching Data: https://nextjs.org/docs/15/app/getting-started/fetching-data

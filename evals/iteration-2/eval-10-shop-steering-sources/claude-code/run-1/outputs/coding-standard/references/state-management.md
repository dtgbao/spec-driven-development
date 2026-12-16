# State management

Where data lives in the browser: server data, cart state and the shopper's session. For the server and client split read rendering.md.

| ID | Impact | Rule |
|---|---|---|
| `state-no-client-session` | HIGH | Never read or store the session ID in the browser |
| `state-cart-from-response` | HIGH | Set the cart state from the response of each cart request |
| `state-derive-totals` | MEDIUM | Compute totals during render with `lib/cart.ts`, and never keep them in state |
| `state-server-data-in-server-components` | MEDIUM | Fetch catalog and product data in a Server Component |

## `state-no-client-session`: Never read or store the session ID in the browser

**Impact:** HIGH. The cookie is HTTP-only on purpose. A copy in client state or in `localStorage` can be read by a script injected into the page.

**Evidence:** `backend/app/session.py:17`, `frontend/lib/api.ts:12-25`, `.specs/shop-core/design.md:17`

**Incorrect (the page keeps its own copy of the ID):**

```tsx
const sid = document.cookie.match(/session_id=([^;]+)/)?.[1];
localStorage.setItem("sid", sid);
```

**Correct (the browser sends the cookie by itself, because `api()` calls `/api` on the same origin):**

```tsx
api<Cart>("/cart").then(setCart, ...);
```

## `state-cart-from-response`: Set the cart state from the response of each cart request

**Impact:** HIGH. The backend knows the stock and the real quantity. A local guess, or a refetch, can show a cart that differs from the database.

**Evidence:** `frontend/app/cart/page.tsx:16-23`, `backend/app/cart.py:31-75`

**Incorrect (change the local copy, then hope it matches):**

```tsx
onRemove={(id) => setCart({ lines: cart.lines.filter((l) => l.product_id !== id) })}
```

**Correct (send the request, then use the `Cart` that comes back):**

```tsx
async function change(request: Promise<Cart>) {
  try {
    setError(null);
    setCart(await request);
  } catch (e) { ... }
}
```

The `catch` block of `cart/page.tsx` uses a cast. Use `instanceof ApiError`, as `err-api-error-instanceof` says.

## `state-derive-totals`: Compute totals during render with `lib/cart.ts`, and never keep them in state

**Impact:** MEDIUM. A total in state goes stale when a line changes. The frontend owns the line subtotal and the cart total. The backend owns the order total, which the page shows as it is.

**Evidence:** `frontend/components/CartView.tsx:41`, `frontend/components/CartView.tsx:48`, `.specs/shop-core/design.md:16`, https://react.dev/learn/choosing-the-state-structure

**Incorrect (a second state that must follow the first):**

```tsx
const [total, setTotal] = useState(0);
```

**Correct (derive it from the lines on each render; show `order.total` for an order):**

```tsx
<p className="font-semibold">Total: {formatUsd(cartTotal(cart.lines))}</p>
```

## `state-server-data-in-server-components`: Fetch catalog and product data in a Server Component

**Impact:** MEDIUM. These pages need no session. A fetch on the server sends less JavaScript and needs no loading state.

**Evidence:** `frontend/app/page.tsx:6-8`, `frontend/app/products/[id]/page.tsx:6-8`, https://nextjs.org/docs/15/app/getting-started/fetching-data

**Incorrect (a client page for public data):**

```tsx
"use client";
useEffect(() => { api<Product[]>("/products").then(setProducts); }, []);
```

**Correct (an `async` page that awaits the client):**

```tsx
export default async function CatalogPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const { q = "" } = await searchParams;
  const products = await api<Product[]>(`/products?q=${encodeURIComponent(q)}`);
```

## Open

- Client data library: the cart and orders pages load with `useState` and `useEffect`. The Next.js docs name the `use` hook, SWR and React Query for Client Components. No library is installed, and no one decided to add one.

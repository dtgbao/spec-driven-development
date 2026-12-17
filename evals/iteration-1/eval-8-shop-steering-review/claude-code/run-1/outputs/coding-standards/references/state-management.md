# State management

Where data lives in the frontend. Fetch errors are in `error-handling.md`. Server and client choice is in `rendering.md`.

| ID | Impact | Rule |
|---|---|---|
| `state-replace-with-response` | HIGH | After a cart change, replace the cart state with the cart that the backend returns. Do not patch it by hand. |
| `state-no-cache` | HIGH | Call the backend with `cache: "no-store"`. Stock, carts and orders change at any time. |
| `state-derive-totals` | MEDIUM | Compute totals while you render, with `lib/cart.ts`. Do not keep them in state. |
| `state-no-global-store` | MEDIUM | Keep state in `useState` in the page. Pass it down as props. Add no store library. |

## `state-replace-with-response`: After a cart change, replace the cart state with the cart that the backend returns. Do not patch it by hand.

**Impact:** HIGH. The backend owns stock and quantities. A local patch can show a quantity that the backend refused.
**Evidence:** `frontend/app/cart/page.tsx:17-24`, `backend/app/cart.py:44-45`

**Incorrect (change the local copy):**

```tsx
setCart({ lines: cart.lines.map((l) => (l.product_id === id ? { ...l, quantity } : l)) });
```

**Correct (send the change, store the answer):**

```tsx
async function change(request: Promise<Cart>) {
  setError(null);
  setCart(await request);
}
change(api<Cart>(`/cart/lines/${id}`, { method: "PATCH", body: JSON.stringify({ quantity }) }));
```

## `state-no-cache`: Call the backend with `cache: "no-store"`. Stock, carts and orders change at any time.

**Impact:** HIGH. A cached response shows old stock or an old cart.
**Evidence:** `frontend/lib/api.ts:17-21`

**Incorrect (plain `fetch` in a page):**

```ts
const res = await fetch(`${process.env.BACKEND_URL}/products`);
```

**Correct (the shared client sets `no-store`):**

```ts
const products = await api<Product[]>(`/products?q=${encodeURIComponent(q)}`);
```

## `state-derive-totals`: Compute totals while you render, with `lib/cart.ts`. Do not keep them in state.

**Impact:** MEDIUM. A stored total can differ from the lines after one update.
**Evidence:** `frontend/components/CartView.tsx:48`, `frontend/lib/cart.ts:4-5`

**Incorrect (total in state):**

```tsx
const [total, setTotal] = useState(0);
```

**Correct (computed from the lines):**

```tsx
<p className="font-semibold">Total: {formatUsd(cartTotal(cart.lines))}</p>
```

## `state-no-global-store`: Keep state in `useState` in the page. Pass it down as props. Add no store library.

**Impact:** MEDIUM. The server owns the data. The app has three client pages with their own data. A store adds a second copy and a library for no gain.
**Evidence:** `frontend/package.json:11-20`, `frontend/app/cart/page.tsx:8-10`

**Incorrect (store library):**

```ts
import { create } from "zustand";
export const useCart = create<{ cart: Cart | null }>(() => ({ cart: null }));
```

**Correct (`useState` in the page):**

```tsx
const [cart, setCart] = useState<Cart | null>(null);
const [error, setError] = useState<string | null>(null);
```

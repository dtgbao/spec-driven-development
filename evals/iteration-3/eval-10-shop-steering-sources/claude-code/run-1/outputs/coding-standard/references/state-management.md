# State management

Where frontend data lives, how it reaches the backend, and how money is computed. The error handling of the client is in `error-handling.md`.

| ID | Impact | Rule |
|---|---|---|
| `state-money-cents` | CRITICAL | Do money arithmetic in integer cents and format with formatUsd(toCents(amount)) |
| `state-api-client` | HIGH | Call the backend only through api<T>() in lib/api.ts |
| `state-page-owns-server-data` | HIGH | Keep server data in the page: an awaited value in a server page, useState in a client page |
| `state-mutation-replaces-state` | HIGH | After a cart change, replace the state with the cart that the backend returns |

## `state-money-cents`: Do money arithmetic in integer cents and format with formatUsd(toCents(amount))

**Impact:** CRITICAL. The backend sends money as a string. `toCents` parses it without a float, so 0.10 plus 0.20 is 30 cents. `lib/money.ts` and `lib/cart.ts` hold all the math. A component never does `Number(price) * quantity`.

**Incorrect (float math and `toFixed`):**

```tsx
<span>${(Number(l.unit_price) * l.quantity).toFixed(2)}</span>
```

**Correct (integer cents through the `lib/` functions):**

```tsx
export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
export const cartTotal = (lines: CartLine[]) => lines.reduce((sum, l) => sum + lineSubtotal(l), 0);

<span>{formatUsd(lineSubtotal(l))}</span>
```

## `state-api-client`: Call the backend only through api<T>() in lib/api.ts

**Impact:** HIGH. `api` picks the base URL (`BACKEND_URL` on the server, `/api` in the browser), sets JSON headers and `cache: "no-store"` (stock and carts change for each request), and throws `ApiError(status, detail)`. A direct `fetch` skips all three.

**Incorrect (a direct fetch with its own URL and no error type):**

```tsx
const res = await fetch("http://localhost:8000/cart");
setCart(await res.json());
```

**Correct (the client):**

```tsx
api<Cart>("/cart").then(setCart, (e) => setError(String(e.detail ?? e.message)));
```

## `state-page-owns-server-data`: Keep server data in the page: an awaited value in a server page, useState in a client page

**Impact:** HIGH. Each page holds its own data and passes it down as props. The repository has no store and no query-cache library, so a component never reads shared data from a module variable.

**Incorrect (data in a module variable that components import):**

```ts
export const cartStore = { cart: null as Cart | null };
```

**Correct (the client page owns the state):**

```tsx
export default function CartPage() {
  const [cart, setCart] = useState<Cart | null>(null);
  const [error, setError] = useState<string | null>(null);
  ...
```

## `state-mutation-replaces-state`: After a cart change, replace the state with the cart that the backend returns

**Impact:** HIGH. Every cart route returns the full `CartOut`. The page sets it as its state, so the screen always shows what the backend holds (stock limits, deleted lines). No local patch and no second request.

**Incorrect (a local patch that can drift from the backend):**

```tsx
await api<Cart>(`/cart/lines/${id}`, { method: "DELETE" });
setCart({ lines: cart.lines.filter((l) => l.product_id !== id) });
```

**Correct (the response is the new state):**

```tsx
async function change(request: Promise<Cart>) {
  try {
    setError(null);
    setCart(await request);
  } catch (e) { ... }
}
```

## Reference

- Next.js 15, fetch and the cache option: https://nextjs.org/docs/15/app/api-reference/functions/fetch

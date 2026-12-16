# Rendering

Server and client components in the Next.js 15 App Router. Fetch rules are in `state-management.md`. Route rules are in `routing.md`.

| ID | Impact | Rule |
|---|---|---|
| `render-split-by-session` | HIGH | Make a page a server component if it needs no session. Make it a client component if it needs the cookie. |
| `render-await-params` | HIGH | Type `params` and `searchParams` as `Promise` and `await` them. |
| `render-api-base-by-runtime` | HIGH | Call the backend only through `api()` from `lib/api.ts`. It picks the base URL for the server or the browser. |
| `render-client-leaf` | MEDIUM | Put `"use client"` on the smallest component that needs state or events. |

## `render-split-by-session`: Make a page a server component if it needs no session. Make it a client component if it needs the cookie.

**Impact:** HIGH. A server component fetch carries no browser cookie. A page that needs the guest session must fetch in the browser.
**Evidence:** `frontend/app/page.tsx:5-8`, `frontend/app/cart/page.tsx:1-13`, `.specs/shop-core/design.md:73`

**Incorrect (cart fetched on the server):**

```tsx
export default async function CartPage() {
  const cart = await api<Cart>("/cart"); // no cookie: a new empty session every time
```

**Correct (client page, fetch in `useEffect`):**

```tsx
"use client";

export default function CartPage() {
  const [cart, setCart] = useState<Cart | null>(null);
  useEffect(() => {
    api<Cart>("/cart").then(setCart, ...);
  }, []);
```

## `render-await-params`: Type `params` and `searchParams` as `Promise` and `await` them.

**Impact:** HIGH. Next.js 15 passes them as promises. Sync access fails at run time.
**Evidence:** `frontend/app/page.tsx:6-7`, `frontend/app/products/[id]/page.tsx:6-7`

**Incorrect (Next.js 14 form):**

```tsx
export default async function ProductPage({ params }: { params: { id: string } }) {
  const product = await getProduct(params.id);
```

**Correct (promise, awaited):**

```tsx
export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const product = await getProduct(id);
```

## `render-api-base-by-runtime`: Call the backend only through `api()` from `lib/api.ts`. It picks the base URL for the server or the browser.

**Impact:** HIGH. On the server the base URL is `BACKEND_URL`. In the browser it is `/api`. A hard-coded base works in one place only.
**Evidence:** `frontend/lib/api.ts:12-14`

**Incorrect (hard-coded base):**

```tsx
const res = await fetch("http://localhost:8000/cart");
```

**Correct (shared client):**

```ts
function baseUrl(): string {
  return typeof window === "undefined" ? (process.env.BACKEND_URL ?? "http://localhost:8000") : "/api";
}
```

## `render-client-leaf`: Put `"use client"` on the smallest component that needs state or events.

**Impact:** MEDIUM. Each `"use client"` file adds JavaScript to the bundle. The product page is a server component with one client leaf.
**Evidence:** `frontend/app/products/[id]/page.tsx:5-16`, `frontend/components/AddToCartButton.tsx:1`

**Incorrect (whole page is a client component for one button):**

```tsx
"use client";
export default function ProductPage() { /* fetch, render detail, handle click */ }
```

**Correct (server page, client leaf):**

```tsx
<ProductDetail product={product} />
<AddToCartButton productId={product.id} stock={product.stock} />
```

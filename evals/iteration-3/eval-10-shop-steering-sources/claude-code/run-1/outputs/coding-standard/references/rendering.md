# Rendering

Which Next.js pages render on the server and which in the browser, and how a page reads its inputs. The component split is in `components.md`.

| ID | Impact | Rule |
|---|---|---|
| `render-session-pages-client` | CRITICAL | Render a page that needs the guest cookie as a client component, and a page that does not as a server component |
| `render-await-params` | HIGH | Type params and searchParams as Promises and await them |
| `render-not-found-for-missing` | MEDIUM | Call notFound() for a missing resource, and keep a not-found.tsx beside the page |

## `render-session-pages-client`: Render a page that needs the guest cookie as a client component, and a page that does not as a server component

**Impact:** CRITICAL. A server component calls the backend with no browser cookie, so each call would start a new guest session and show an empty cart. The catalog and product pages need no session and are async server components. The cart, checkout and orders pages are client pages that call `/api`, so the browser sends the cookie.

**Incorrect (a server component reads the cart):**

```tsx
export default async function CartPage() {
  const cart = await api<Cart>("/cart");
  return <CartView cart={cart} ... />;
}
```

**Correct (a client page that fetches in the browser):**

```tsx
"use client";

export default function CartPage() {
  const [cart, setCart] = useState<Cart | null>(null);

  useEffect(() => {
    api<Cart>("/cart").then(setCart, (e) => setError(String(e.detail ?? e.message)));
  }, []);
  ...
```

## `render-await-params`: Type params and searchParams as Promises and await them

**Impact:** HIGH. Next.js 15 passes them as Promises. Synchronous access still works for now, but the docs say it will be deprecated.

**Incorrect (synchronous access (the Next.js 14 form)):**

```tsx
export default async function ProductPage({ params }: { params: { id: string } }) {
  const product = await getProduct(params.id);
```

**Correct (a Promise, awaited):**

```tsx
export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const product = await getProduct(id);
```

## `render-not-found-for-missing`: Call notFound() for a missing resource, and keep a not-found.tsx beside the page

**Impact:** MEDIUM. The product page must show "Product not found" with HTTP status 404. `getProduct` returns `null` on 404 and on 422 (a non-numeric id), and the page calls `notFound()`.

**Incorrect (a 200 page with an inline message):**

```tsx
if (product === null) return <p>Product not found</p>;
```

**Correct (`notFound()`, rendered by `not-found.tsx`):**

```tsx
const product = await getProduct(id);
if (product === null) notFound();
```

## Reference

- Next.js 15, Server and Client Components: https://nextjs.org/docs/15/app/getting-started/server-and-client-components
- Next.js 15, page.js (params and searchParams): https://nextjs.org/docs/15/app/api-reference/file-conventions/page
- Next.js 15, notFound: https://nextjs.org/docs/15/app/api-reference/functions/not-found

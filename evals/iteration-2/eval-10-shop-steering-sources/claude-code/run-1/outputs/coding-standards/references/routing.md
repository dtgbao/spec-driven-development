# Routing

Route folders, links and the not-found page in `frontend/app/`. For the server and client choice read rendering.md. For the `/api` rewrite read api-standards.md.

| ID | Impact | Rule |
|---|---|---|
| `route-not-found-segment` | MEDIUM | Call `notFound()` for a missing resource, and put a `not-found.tsx` beside the page |
| `route-link` | MEDIUM | Navigate between pages with `Link` from `next/link` |
| `route-page-shell` | LOW | Start a page with the same `main` and `h1` classes |

## `route-not-found-segment`: Call `notFound()` for a missing resource, and put a `not-found.tsx` beside the page

**Impact:** MEDIUM. A missing product must give the 404 page "Product not found", not an error page or an empty product.

**Evidence:** `frontend/app/products/[id]/page.tsx:9`, `frontend/app/products/[id]/not-found.tsx:1-3`, https://nextjs.org/docs/15/app/api-reference/functions/not-found

**Incorrect (render an empty page for a missing product):**

```tsx
return <ProductDetail product={product as Product} />;
```

**Correct (stop the render, and the segment's `not-found.tsx` shows the text):**

```tsx
const product = await getProduct(id);
if (product === null) notFound();
```

## `route-link`: Navigate between pages with `Link` from `next/link`

**Impact:** MEDIUM. A plain `<a>` reloads the whole page. `Link` is the Next.js way to move between routes.

**Evidence:** `frontend/components/ProductList.tsx:11`, `frontend/components/CartView.tsx:49-51`, https://nextjs.org/docs/15/app/api-reference/components/link

**Incorrect (an anchor):**

```tsx
<a href="/checkout" className="underline">Checkout</a>
```

**Correct (the component):**

```tsx
import Link from "next/link";

<Link href="/checkout" className="underline">Checkout</Link>
```

The search form is the one exception. It is a plain GET form to `/` with a `q` field, so the term is in the URL and the catalog stays a Server Component (`frontend/components/SearchForm.tsx:6`).

## `route-page-shell`: Start a page with the same `main` and `h1` classes

**Impact:** LOW. All pages share one width and one title size. A page with its own classes looks out of place.

**Evidence:** `frontend/app/cart/page.tsx:26-27`, `frontend/app/checkout/page.tsx:30-31`, `frontend/app/orders/page.tsx:16-17`

**Incorrect (new classes for one page):**

```tsx
<div className="p-2"><h2 className="text-lg">Wishlist</h2></div>
```

**Correct (the shell of the other pages; the page is a folder `app/<route>/page.tsx` that renders one component from `components/`):**

```tsx
<main className="mx-auto grid max-w-3xl gap-4 p-6">
  <h1 className="text-2xl font-semibold">Orders</h1>
```

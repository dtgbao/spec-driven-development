# Rendering

The server and client split in the Next.js 15 App Router. For data in the browser read state-management.md. For routes read routing.md.

| ID | Impact | Rule |
|---|---|---|
| `render-session-pages-are-client` | HIGH | Make the pages that need the shopper's cookie Client Components |
| `render-server-by-default` | HIGH | Keep a component a Server Component unless it needs state, an effect or an event handler |
| `render-await-params` | HIGH | Type `params` and `searchParams` as a `Promise` and await them |

## `render-session-pages-are-client`: Make the pages that need the shopper's cookie Client Components

**Impact:** HIGH. A Server Component fetches from the Next.js server, which has no browser cookie. The cart would show the cart of a new, empty session.

**Evidence:** `frontend/app/cart/page.tsx:1`, `frontend/app/checkout/page.tsx:1`, `frontend/app/orders/page.tsx:1`, `.specs/shop-core/design.md:37`, https://nextjs.org/docs/15/app/getting-started/server-and-client-components

**Incorrect (the cart page as a Server Component):**

```tsx
export default async function CartPage() {
  const cart = await api<Cart>("/cart");
```

**Correct (the cart, checkout and orders pages are client pages that call `/api` from the browser; the catalog and the product page are Server Components):**

```tsx
"use client";

export default function CartPage() {
  useEffect(() => { api<Cart>("/cart").then(setCart, ...); }, []);
```

## `render-server-by-default`: Keep a component a Server Component unless it needs state, an effect or an event handler

**Impact:** HIGH. `"use client"` sends the component and its imports to the browser. A display component with no interaction gains nothing from it.

**Evidence:** `frontend/components/ProductList.tsx:1-5`, `frontend/components/CartView.tsx:1-13`, `frontend/components/AddToCartButton.tsx:1`, `frontend/components/CheckoutForm.tsx:1`, https://nextjs.org/docs/15/app/getting-started/server-and-client-components

**Incorrect (a directive on a display component):**

```tsx
"use client";

export function ProductList({ products }: { products: Product[] }) { ... }
```

**Correct (the directive only on the leaf that uses `useState`):**

```tsx
"use client";

import { useState } from "react";

export function AddToCartButton({ productId, stock }: { productId: number; stock: number }) {
  const [message, setMessage] = useState<string | null>(null);
```

`CartView` has no directive. It is rendered inside a client page, so it runs on the client, and it needs no directive of its own.

## `render-await-params`: Type `params` and `searchParams` as a `Promise` and await them

**Impact:** HIGH. Since Next.js 15 both are Promises. The synchronous form is the Next.js 14 form.

**Evidence:** `frontend/app/page.tsx:6-7`, `frontend/app/products/[id]/page.tsx:6-7`, https://nextjs.org/docs/15/app/api-reference/file-conventions/page

**Incorrect (the Next.js 14 form):**

```tsx
export default async function ProductPage({ params }: { params: { id: string } }) {
  const product = await getProduct(params.id);
```

**Correct (a Promise in the type, and `await` before use):**

```tsx
export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
```

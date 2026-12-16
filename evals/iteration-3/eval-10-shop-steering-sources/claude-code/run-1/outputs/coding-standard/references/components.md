# Components

React components in `frontend/components/` and the pages that use them. The server and client split of the pages is in `rendering.md`. The form components are also in `forms-validation.md`.

| ID | Impact | Rule |
|---|---|---|
| `comp-page-fetches-component-renders` | HIGH | Fetch display data in the page and pass it to one component as props |
| `comp-client-only-when-needed` | HIGH | Add "use client" only to a component that has state or an event handler |
| `comp-shadcn-primitives` | MEDIUM | Build controls from the shadcn/ui primitives in components/ui |

## `comp-page-fetches-component-renders`: Fetch display data in the page and pass it to one component as props

**Impact:** HIGH. A component that only renders from props needs no network in its test (jsdom, no mock). The page owns the request and the state. A component that changes data gets a callback prop, such as `onQuantity` and `onRemove` on `CartView`.

**Incorrect (the display component fetches by itself):**

```tsx
export function ProductList() {
  const [products, setProducts] = useState<Product[]>([]);
  useEffect(() => { api<Product[]>("/products").then(setProducts); }, []);
  ...
}
```

**Correct (the page fetches, the component renders):**

```tsx
// app/page.tsx
const products = await api<Product[]>(`/products?q=${encodeURIComponent(q)}`);
return <ProductList products={products} />;

// components/ProductList.tsx
export function ProductList({ products }: { products: Product[] }) { ... }
```

## `comp-client-only-when-needed`: Add "use client" only to a component that has state or an event handler

**Impact:** HIGH. A Server Component sends no JavaScript to the browser. `ProductList`, `ProductDetail`, `OrderList` and `CartView` have no directive. `AddToCartButton` and `CheckoutForm` have one, because they hold state and handlers.

**Incorrect (a directive on a component that only renders):**

```tsx
"use client";

export function ProductDetail({ product }: { product: Product }) {
  return <article>...</article>;
}
```

**Correct (the directive is on the component with `useState`):**

```tsx
"use client";

import { useState } from "react";

export function AddToCartButton({ productId, stock }: { productId: number; stock: number }) {
  const [message, setMessage] = useState<string | null>(null);
  ...
```

## `comp-shadcn-primitives`: Build controls from the shadcn/ui primitives in components/ui

**Impact:** MEDIUM. `Button`, `Input` and `Card` carry the look of the shop (variants, disabled style) in one place. New primitives come from the shadcn CLI, set up by `components.json`. Class names merge through `cn()`.

**Incorrect (a raw element with its own classes):**

```tsx
<button className="rounded bg-black px-4 py-2 text-white" onClick={add}>Add to cart</button>
```

**Correct (the primitive):**

```tsx
import { Button } from "@/components/ui/button";

<Button disabled={stock === 0} onClick={add}>
  Add to cart
</Button>
```

## Reference

- Next.js 15, Server and Client Components: https://nextjs.org/docs/15/app/getting-started/server-and-client-components
- shadcn/ui, CLI: https://ui.shadcn.com/docs/cli

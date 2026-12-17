# Rendering

Server and client files, async request values and not-found pages of the Next.js 15 app.
Read [state-management](state-management.md) for the data each kind of page fetches.

Applies to: `frontend/app/**/*.tsx`, `frontend/lib/api.ts`

| ID | Impact | Rule |
|---|---|---|
| `render-await-params` | CRITICAL | Type `params` and `searchParams` as a `Promise` and `await` them in an async page |
| `render-server-by-default` | HIGH | Keep a page a server component, and add `"use client"` only to a file that needs state, effects or event handlers |
| `render-not-found` | MEDIUM | Return `null` from the fetch helper for a missing resource, and call `notFound()` in the page |
| `render-search-get-form` | MEDIUM | Make search a plain GET form that the server page reads from `searchParams` |

## `render-await-params`: Type `params` and `searchParams` as a `Promise` and `await` them in an async page (CRITICAL)

- Next.js 15 made both values asynchronous. The old synchronous access still works but is deprecated.
- A page written from older examples warns in development and breaks in a later version.

**Incorrect (the Next.js 14 form):**

```tsx
export default async function CatalogPage({ searchParams }: { searchParams: { q?: string } }) {
  const q = searchParams.q ?? "";
```

**Correct (`frontend/app/page.tsx`):**

```tsx
export default async function CatalogPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const { q = "" } = await searchParams;
```

## `render-server-by-default`: Keep a page a server component, and add `"use client"` only to a file that needs state, effects or event handlers (HIGH)

- The directive marks a boundary, and all code below it goes to the browser.
- A server component can not pass a function to a client component, because functions are not serializable.
- Presentational components such as `ProductList` and `CartView` have no directive. The page that owns the state has it.

**Incorrect (the directive on a view):**

```tsx
"use client";

export function ProductList({ products }: { products: Product[] }) {
```

**Correct (`frontend/app/cart/page.tsx`, `frontend/components/CartView.tsx`):**

```tsx
"use client";

import { CartView } from "@/components/CartView";
```

## `render-not-found`: Return `null` from the fetch helper for a missing resource, and call `notFound()` in the page (MEDIUM)

- A missing product is a normal case, so `getProduct` turns a 404 or 422 into `null`.
- The page then calls `notFound()`, and `not-found.tsx` shows "Product not found".

**Incorrect (a text drawn by the page):**

```tsx
if (product === null) return <p>Product not found</p>;
```

**Correct (`frontend/app/products/[id]/page.tsx`):**

```tsx
const product = await getProduct(id);
if (product === null) notFound();
```

## `render-search-get-form`: Make search a plain GET form that the server page reads from `searchParams` (MEDIUM)

- The form works with no client code, and the result page has a URL that a guest can share.
- `SearchForm` has no state, so it needs no `"use client"`.

**Incorrect (search state in the browser):**

```tsx
const [q, setQ] = useState("");
useEffect(() => { api(`/products?q=${q}`).then(setProducts); }, [q]);
```

**Correct (`frontend/components/SearchForm.tsx`):**

```tsx
<form action="/" method="get" className="flex gap-2">
  <Input name="q" defaultValue={q} placeholder="Search products" aria-label="Search" />
```

## Reference

- Next.js 15, `page.js` (params and searchParams are Promises): https://nextjs.org/docs/15/app/api-reference/file-conventions/page
- Next.js 15, Upgrading to version 15 (async request APIs): https://nextjs.org/docs/15/app/guides/upgrading/version-15
- Next.js 15, Server and Client Components: https://nextjs.org/docs/15/app/getting-started/server-and-client-components
- Next.js 15, `use client`: https://nextjs.org/docs/15/app/api-reference/directives/use-client
- Next.js 15, `notFound`: https://nextjs.org/docs/15/app/api-reference/functions/not-found
- Next.js 15, `not-found.js`: https://nextjs.org/docs/15/app/api-reference/file-conventions/not-found

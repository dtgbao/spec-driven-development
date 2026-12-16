# Routing

Pages, links and the API proxy. Server and client choice is in `rendering.md`.

| ID | Impact | Rule |
|---|---|---|
| `route-api-proxy` | HIGH | Let the browser call `/api/*` only. Next.js rewrites it to FastAPI. Add no CORS and no direct call to port 8000. |
| `route-encode-params` | HIGH | Wrap each user value in a path or query with `encodeURIComponent`. |
| `route-not-found` | MEDIUM | For a missing record, return `null` from the fetch helper. The page then calls `notFound()`. |
| `route-next-link` | LOW | Link to pages with `next/link`. |

## `route-api-proxy`: Let the browser call `/api/*` only. Next.js rewrites it to FastAPI. Add no CORS and no direct call to port 8000.

**Impact:** HIGH. One origin gives a first-party cookie. It also needs no CORS code. A direct call to port 8000 adds a second origin and cookie trouble.
**Evidence:** `frontend/next.config.ts:5-7`, `.specs/shop-core/design.md:16`, `.specs/shop-core/design.md:112-134`

**Incorrect (direct call with CORS):**

```ts
fetch("http://localhost:8000/cart", { credentials: "include" })
```

```python
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_credentials=True)
```

**Correct (rewrite):**

```ts
rewrites: async () => [{ source: "/api/:path*", destination: `${backend}/:path*` }],
```

## `route-encode-params`: Wrap each user value in a path or query with `encodeURIComponent`.

**Impact:** HIGH. A raw value can add query keys or change the path.
**Evidence:** `frontend/app/page.tsx:8`, `frontend/lib/api.ts:29`

**Incorrect (raw value):**

```ts
await api<Product[]>(`/products?q=${q}`);
```

**Correct (encoded):**

```ts
await api<Product[]>(`/products?q=${encodeURIComponent(q)}`);
```

## `route-not-found`: For a missing record, return `null` from the fetch helper. The page then calls `notFound()`.

**Impact:** MEDIUM. The user sees the page `not-found.tsx` with a 404, not an error page. Only 404 and 422 mean "missing". Other errors must still throw.
**Evidence:** `frontend/lib/api.ts:27-34`, `frontend/app/products/[id]/page.tsx:9-10`, `frontend/app/products/[id]/not-found.tsx`

**Incorrect (catch every error):**

```ts
try { return await api<Product>(`/products/${id}`); } catch { return null; }
```

**Correct (only 404 and 422):**

```ts
} catch (error) {
  if (error instanceof ApiError && (error.status === 404 || error.status === 422)) return null;
  throw error;
}
```

## `route-next-link`: Link to pages with `next/link`.

**Impact:** LOW. A plain `<a>` reloads the page and loses the client router.
**Evidence:** `frontend/components/CartView.tsx:2`, `frontend/components/CartView.tsx:52-54`, `frontend/components/ProductList.tsx:10`

**Incorrect (anchor):**

```tsx
<a href="/checkout" className="underline">Checkout</a>
```

**Correct (`Link`):**

```tsx
<Link href="/checkout" className="underline">
  Checkout
</Link>
```

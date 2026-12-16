# Routing

Page routes, the `/api` proxy and links in the Next.js app. The cookie and origin reasons are in `rendering.md` and `configuration.md`.

| ID | Impact | Rule |
|---|---|---|
| `route-api-rewrite` | CRITICAL | Reach the backend from the browser only through the /api rewrite |
| `route-encode-params` | HIGH | Wrap each value that you put into a backend path or query in encodeURIComponent |
| `route-search-in-url` | MEDIUM | Keep the search term in the URL, with a plain GET form to / and the field q |
| `route-next-link` | LOW | Navigate between pages with next/link |

## `route-api-rewrite`: Reach the backend from the browser only through the /api rewrite

**Impact:** CRITICAL. One origin means a first-party session cookie and no CORS code. `next.config.ts` rewrites `/api/:path*` to `BACKEND_URL`. Browser code never names the backend host, and the backend never adds `CORSMiddleware`.

**Incorrect (CORS with credentials and a second origin):**

```python
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_credentials=True)
```

**Correct (a rewrite):**

```ts
const nextConfig: NextConfig = {
  rewrites: async () => [{ source: "/api/:path*", destination: `${backend}/:path*` }],
};
```

## `route-encode-params`: Wrap each value that you put into a backend path or query in encodeURIComponent

**Impact:** HIGH. A search term or an id from the URL can hold `&`, `/` or `?`. Unencoded, it changes the request.

**Incorrect (a raw value in the query):**

```ts
const products = await api<Product[]>(`/products?q=${q}`);
```

**Correct (encoded):**

```ts
const products = await api<Product[]>(`/products?q=${encodeURIComponent(q)}`);
```

## `route-search-in-url`: Keep the search term in the URL, with a plain GET form to / and the field q

**Impact:** MEDIUM. The URL is the state: a reload or a shared link shows the same list, and the catalog page stays a server component that reads `searchParams`.

**Incorrect (a client state and an effect that refetches):**

```tsx
const [q, setQ] = useState("");
useEffect(() => { api(`/products?q=${q}`).then(setProducts); }, [q]);
```

**Correct (a GET form):**

```tsx
<form action="/" method="get" className="flex gap-2">
  <Input name="q" defaultValue={q} placeholder="Search products" aria-label="Search" />
  <Button type="submit">Search</Button>
</form>
```

## `route-next-link`: Navigate between pages with next/link

**Impact:** LOW. `Link` does client-side navigation and prefetching, and a plain anchor reloads the page.

**Incorrect (a plain anchor):**

```tsx
<a href={`/products/${p.id}`}>{p.name}</a>
```

**Correct (`Link`):**

```tsx
<Link href={`/products/${p.id}`} className="font-medium underline">
  {p.name}
</Link>
```

## Reference

- Next.js 15, rewrites: https://nextjs.org/docs/15/app/api-reference/config/next-config-js/rewrites
- Next.js 15, Link: https://nextjs.org/docs/15/app/api-reference/components/link

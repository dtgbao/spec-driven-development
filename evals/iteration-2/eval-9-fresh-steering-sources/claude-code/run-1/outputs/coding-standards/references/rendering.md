# Rendering

Caching and streaming in the Next.js 15 App Router of `frontend/`. For the server and client split see `references/components.md`.

| ID | Impact | Rule |
|---|---|---|
| `render-fetch-uncached-default` | HIGH | Do not assume that `fetch` is cached. Opt in to caching on each call. |
| `render-get-handler-dynamic` | MEDIUM | Do not assume that a `GET` Route Handler is cached. |
| `render-loading-suspense` | MEDIUM | Stream a slow part of a page with `loading.tsx` or `<Suspense>`. |

## `render-fetch-uncached-default`: Do not assume that `fetch` is cached. Opt in to caching on each call.

**Impact:** HIGH. In Next.js 15 "by default, `fetch` requests are not cached". Code that assumes a cache makes a request on each render, and a call that needs a cache or fresh data must say so.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/caching-and-revalidating, https://nextjs.org/docs/15/app/getting-started/fetching-data

**Incorrect (relies on a cache that does not exist):**

```ts
// no option: not cached, although the code treats it as a cached read
const res = await fetch(`${API}/menu`)
```

**Correct (the cache is a decision of the call):**

```ts
const menu = await fetch(`${API}/menu`, { next: { revalidate: 3600 } })   // cached, revalidated each hour
const day  = await fetch(`${API}/bookings?day=${d}`, { cache: 'no-store' }) // always fresh
```

## `render-get-handler-dynamic`: Do not assume that a `GET` Route Handler is cached.

**Impact:** MEDIUM. The default of `GET` handlers changed from static to dynamic in Next.js 15. Code that expects a static response gets a new run on each request.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/api-reference/file-conventions/route

**Incorrect (expects a static result):**

```ts
export async function GET() {
  return Response.json(await loadMenu()) // runs on each request in Next.js 15
}
```

**Correct (the cache is set on the route with a revalidate time, as the docs show):**

```ts
export const revalidate = 60

export async function GET() {
  return Response.json(await loadMenu())
}
```

## `render-loading-suspense`: Stream a slow part of a page with `loading.tsx` or `<Suspense>`.

**Impact:** MEDIUM. Without a boundary, one slow query holds the whole page.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/layouts-and-pages, https://nextjs.org/docs/15/app/getting-started/fetching-data

**Incorrect (the page waits for the slow part):**

```tsx
export default async function Page() {
  const rows = await getSlowReport()
  return <Report rows={rows} />
}
```

**Correct (`loading.tsx` wraps the page in `<Suspense>`, or wrap one part):**

```tsx
// app/staff/loading.tsx
export default function Loading() { return <p>Loading</p> }
```

## Open

- Which pages are static and which are dynamic: not decided. The day list of the staff is likely dynamic. The Next.js docs say that the streaming section of the fetching page assumes `cacheComponents`, which was a canary option in 15, so do not use it without a decision.

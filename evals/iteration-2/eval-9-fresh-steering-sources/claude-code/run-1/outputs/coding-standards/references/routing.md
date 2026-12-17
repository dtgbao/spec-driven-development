# Routing

Routes, links and middleware in the Next.js 15 App Router of `frontend/`. For caching see `references/rendering.md`.

| ID | Impact | Rule |
|---|---|---|
| `route-await-params` | HIGH | Type `params` and `searchParams` as Promises and `await` them. |
| `route-client-use-params` | MEDIUM | Read `params` in a Client Component with `use()`. A Client Component cannot be `async`. |
| `route-link-component` | MEDIUM | Navigate to an internal route with `<Link>` from `next/link`. |
| `route-middleware-placement` | MEDIUM | Keep one `middleware.ts` at the root of the app, with a constant `matcher`. |

## `route-await-params`: Type `params` and `searchParams` as Promises and `await` them.

**Impact:** HIGH. Both are Promises since Next.js 15. The synchronous access still works for now, but the docs say it will be deprecated. Code from Next.js 14 reads a Promise as an object.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/api-reference/file-conventions/page, https://nextjs.org/docs/15/app/api-reference/file-conventions/route

**Incorrect (Next.js 14 form):**

```tsx
export default function Page({ params }: { params: { id: string } }) {
  return <Booking id={params.id} />
}
```

**Correct (the form of the docs; a Route Handler gets `context.params` as a Promise too):**

```tsx
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  return <Booking id={id} />
}
```

## `route-client-use-params`: Read `params` in a Client Component with `use()`. A Client Component cannot be `async`.

**Impact:** MEDIUM. An `async` Client Component is not valid. The `use` hook reads the Promise.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/api-reference/file-conventions/page

**Incorrect (an async Client Component):**

```tsx
'use client'
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
}
```

**Correct (`use` from `react`):**

```tsx
'use client'
import { use } from 'react'

export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params)
}
```

## `route-link-component`: Navigate to an internal route with `<Link>` from `next/link`.

**Impact:** MEDIUM. `<Link>` prefetches the route by default. A plain anchor does not.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/linking-and-navigating

**Incorrect (a plain anchor):**

```tsx
<a href={`/bookings/${booking.id}`}>Open</a>
```

**Correct (the form of the docs):**

```tsx
import Link from 'next/link'

<Link href={`/bookings/${booking.id}`}>Open</Link>
```

## `route-middleware-placement`: Keep one `middleware.ts` at the root of the app, with a constant `matcher`.

**Impact:** MEDIUM. Middleware runs on every route unless a `matcher` limits it. The `matcher` must be a constant that starts with `/`, because Next.js analyzes it statically and ignores a variable.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/api-reference/file-conventions/middleware

**Incorrect (a variable in the matcher, no limit):**

```ts
const paths = ['/staff/:path*']
export const config = { matcher: paths }
```

**Correct (a constant; the file is `frontend/middleware.ts`, beside `app`, or in `src` if the app uses it):**

```ts
export const config = { matcher: ['/staff/:path*'] }
```

## Open

- The `src/` folder: with it, `app/` and `middleware.ts` move into `frontend/src/`. Not decided.
- How the pages call FastAPI: directly from Server Components, or through Route Handlers that proxy the API. The code has no call yet. This decides whether the app needs Route Handlers.

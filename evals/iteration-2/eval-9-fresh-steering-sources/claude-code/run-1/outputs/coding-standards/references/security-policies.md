# Security policies

Authorization and secrets in the Next.js app (`frontend/`). The FastAPI side is in `references/api-standards.md` (output models) and `references/configuration.md` (settings).

| ID | Impact | Rule |
|---|---|---|
| `sec-action-auth` | CRITICAL | Verify the user inside each Server Action and Route Handler. |
| `sec-public-env-prefix` | CRITICAL | Never put a secret in a variable with the `NEXT_PUBLIC_` prefix. |
| `sec-middleware-optimistic` | HIGH | Use middleware for optimistic cookie checks only, and never as the only check. |
| `sec-layout-checks` | HIGH | Put an authorization check next to the data that it protects, not only in a layout. |

## `sec-action-auth`: Verify the user inside each Server Action and Route Handler.

**Impact:** CRITICAL. A Server Action is a public endpoint. A check in the page that shows the button does not stop a direct call, and the staff data of the bookings leaks or changes.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/guides/authentication

**Incorrect (no check in the action):**

```ts
'use server'
export async function cancelBooking(id: string) {
  await api.cancel(id)
}
```

**Correct (the form of the docs: the action verifies the session, a Route Handler returns 401 or 403):**

```ts
'use server'
import { verifySession } from '@/app/lib/dal'

export async function cancelBooking(id: string) {
  const session = await verifySession()
  if (session?.role !== 'staff') return null
  await api.cancel(id)
}
```

## `sec-public-env-prefix`: Never put a secret in a variable with the `NEXT_PUBLIC_` prefix.

**Impact:** CRITICAL. Next.js inlines each `NEXT_PUBLIC_` variable into the browser bundle at build time. A secret with that prefix is public.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/guides/environment-variables

**Incorrect (a secret in the client bundle):**

```bash
NEXT_PUBLIC_API_TOKEN=s3cr3t
```

**Correct (no prefix: the value stays on the server):**

```bash
API_TOKEN=...
```

## `sec-middleware-optimistic`: Use middleware for optimistic cookie checks only, and never as the only check.

**Impact:** HIGH. Middleware runs on every route. A database call in it slows each request, and a check there does not cover the Server Actions that you call directly.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/guides/authentication, https://nextjs.org/docs/15/app/api-reference/file-conventions/middleware

**Incorrect (a database check in middleware, and nothing else):**

```ts
export async function middleware(req: NextRequest) {
  const user = await db.sessions.find(req.cookies.get('session')?.value)
  if (!user) return NextResponse.redirect(new URL('/login', req.url))
}
```

**Correct (read the cookie only; the data access layer checks the session again, see `sec-action-auth`):**

```ts
export function middleware(req: NextRequest) {
  if (!req.cookies.has('session')) {
    return NextResponse.redirect(new URL('/login', req.url))
  }
}
```

## `sec-layout-checks`: Put an authorization check next to the data that it protects, not only in a layout.

**Impact:** HIGH. A layout does not render again when the user moves between pages (Partial Rendering). A check there does not run for each page.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/guides/authentication

**Incorrect (the check is in the layout only):**

```tsx
// app/staff/layout.tsx
export default async function Layout({ children }: { children: React.ReactNode }) {
  await verifySession()
  return <>{children}</>
}
// app/staff/day/page.tsx reads all bookings with no check
```

**Correct (the function that reads the data verifies the session):**

```ts
// app/lib/dal.ts
import 'server-only'
export async function getBookingsOfDay(day: string) {
  const session = await verifySession()
  if (!session) return null
  return fetchBookings(day)
}
```

## Open

- Authentication of the staff: a session cookie with the data access layer of the Next.js docs, or a token that FastAPI issues. The current FastAPI docs show PyJWT and `pwdlib` with Argon2, but that tutorial page has no version, and neither package is in `backend/pyproject.toml`. Nothing exists in the code today.
- Cookie flags for the session (`httpOnly`, `secure`, `sameSite`), the CORS rules of the API, the dependency audit and `SECURITY.md`: not decided.

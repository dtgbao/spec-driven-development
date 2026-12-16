# Error handling

Expected and unexpected errors in the Next.js app and in the FastAPI API. For the form side of an expected error see `references/forms-validation.md`.

| ID | Impact | Rule |
|---|---|---|
| `err-expected-errors-return` | HIGH | Return an expected error from a Server Action as a value. Do not throw it. |
| `err-api-http-exception` | HIGH | Raise `HTTPException` with a status code for an expected API failure. |
| `err-error-boundary-client` | MEDIUM | Write `error.tsx` as a Client Component, and catch errors of event handlers with `try`/`catch`. |
| `err-not-found` | MEDIUM | Call `notFound()` for a missing record in a page. |

## `err-expected-errors-return`: Return an expected error from a Server Action as a value. Do not throw it.

**Impact:** HIGH. A thrown error goes to the nearest error boundary and replaces the page. A table that is already booked is an expected case, and the form must show it.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/error-handling

**Incorrect (throws an expected error):**

```ts
'use server'
export async function createBooking(prev: unknown, formData: FormData) {
  const res = await api.create(formData)
  if (!res.ok) throw new Error('Table is not free')
}
```

**Correct (returns the message; the component reads it with `useActionState`):**

```ts
'use server'
export async function createBooking(prev: unknown, formData: FormData) {
  const res = await api.create(formData)
  if (!res.ok) return { message: 'Table is not free' }
}
```

## `err-api-http-exception`: Raise `HTTPException` with a status code for an expected API failure.

**Impact:** HIGH. A dict that is returned with status 200 looks like success to the client and to the OpenAPI schema.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/tutorial/handling-errors/

**Incorrect (an error with status 200):**

```python
@router.get("/bookings/{booking_id}")
def read_booking(booking_id: int, session: SessionDep):
    booking = session.get(Booking, booking_id)
    if booking is None:
        return {"error": "not found"}
```

**Correct (the form of the docs):**

```python
from fastapi import HTTPException

@router.get("/bookings/{booking_id}")
def read_booking(booking_id: int, session: SessionDep):
    booking = session.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking
```

## `err-error-boundary-client`: Write `error.tsx` as a Client Component, and catch errors of event handlers with `try`/`catch`.

**Impact:** MEDIUM. An error boundary needs `'use client'`. It does not catch errors in event handlers or in async code, so those errors go unseen without a `try`/`catch`.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/error-handling

**Incorrect (a Server Component as the boundary):**

```tsx
// app/error.tsx
export default function Error({ error }: { error: Error }) {
  return <p>{error.message}</p>
}
```

**Correct (`'use client'`, with `error` and `reset`):**

```tsx
// app/error.tsx
'use client'

export default function Error({ error, reset }: { error: Error; reset: () => void }) {
  return <button onClick={reset}>Try again</button>
}
```

## `err-not-found`: Call `notFound()` for a missing record in a page.

**Impact:** MEDIUM. A page that renders an empty shell for a missing record answers with status 200.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/error-handling

**Incorrect (an empty page):**

```tsx
const booking = await getBooking(id)
if (!booking) return <p>Nothing here</p>
```

**Correct (the `not-found` file of the route renders):**

```tsx
import { notFound } from 'next/navigation'

const booking = await getBooking(id)
if (!booking) notFound()
```

## Open

- The error body of the API (the `detail` form, an error code, and how the default 422 body of validation is shown to the client): not decided.
- Retries, and what to log at each level: not decided. No logger exists.

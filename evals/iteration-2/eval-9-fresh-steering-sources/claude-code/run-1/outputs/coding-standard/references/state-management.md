# State management

Where state lives in the React and Next.js code of `frontend/`. For the split between server and client see `references/components.md`.

| ID | Impact | Rule |
|---|---|---|
| `state-server-data-in-server-components` | HIGH | Fetch the data of a page in an async Server Component. |
| `state-derive-in-render` | MEDIUM | Compute a value from props or state during render. Do not store it in state. |
| `state-reset-with-key` | MEDIUM | Reset the state of a component with a `key`, not with an Effect. |
| `state-single-owner` | MEDIUM | Keep each piece of state in one component, the closest common parent of its readers. |

## `state-server-data-in-server-components`: Fetch the data of a page in an async Server Component.

**Impact:** HIGH. A fetch in a Client Component with `useEffect` adds client code, and the React docs recommend the data fetching of a framework over a hand-written Effect. A Server Component fetches close to the source and keeps secrets on the server.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/fetching-data, https://react.dev/learn/you-might-not-need-an-effect

**Incorrect (an Effect fetches the bookings):**

```tsx
'use client'
export function Bookings({ day }: { day: string }) {
  const [rows, setRows] = useState<Booking[]>([])
  useEffect(() => { fetch(`/api/bookings?day=${day}`).then(r => r.json()).then(setRows) }, [day])
  return <List rows={rows} />
}
```

**Correct (an async Server Component):**

```tsx
export async function Bookings({ day }: { day: string }) {
  const rows: Booking[] = await getBookings(day)
  return <List rows={rows} />
}
```

## `state-derive-in-render`: Compute a value from props or state during render. Do not store it in state.

**Impact:** MEDIUM. A copy in state and an Effect that updates it cause an extra render and let the two values disagree.

**Evidence:** user, 2026-12-16, https://react.dev/learn/you-might-not-need-an-effect, https://react.dev/learn/choosing-the-state-structure

**Incorrect (redundant state):**

```tsx
const [seated, setSeated] = useState(0)
useEffect(() => setSeated(bookings.filter(b => b.seated).length), [bookings])
```

**Correct (the value is computed in render; `useMemo` only if the work is expensive):**

```tsx
const seated = bookings.filter(b => b.seated).length
```

## `state-reset-with-key`: Reset the state of a component with a `key`, not with an Effect.

**Impact:** MEDIUM. An Effect that clears state when a prop changes renders the old state first, then the new one.

**Evidence:** user, 2026-12-16, https://react.dev/learn/you-might-not-need-an-effect

**Incorrect (an Effect resets the note):**

```tsx
useEffect(() => setNote(''), [bookingId])
```

**Correct (a new key gives a new component with new state):**

```tsx
<NoteEditor key={bookingId} bookingId={bookingId} />
```

## `state-single-owner`: Keep each piece of state in one component, the closest common parent of its readers.

**Impact:** MEDIUM. The same state in two components can disagree. React documents lifting the state to the closest common parent and passing it down by props.

**Evidence:** user, 2026-12-16, https://react.dev/learn/sharing-state-between-components

**Incorrect (each child holds its own copy):**

```tsx
function DayFilter() { const [day, setDay] = useState(today) ... }
function DayHeader() { const [day, setDay] = useState(today) ... }
```

**Correct (the parent owns it):**

```tsx
function DayView() {
  const [day, setDay] = useState(today)
  return (<><DayFilter day={day} onChange={setDay} /><DayHeader day={day} /></>)
}
```

## Open

- A client data library (SWR or React Query) for data that the browser must fetch or refresh: neither is in the manifest. The Next.js docs name both. Not decided.
- Shared client state beyond props and context (a store library): not decided.
- Whether the selected day lives in the URL (`searchParams`) or in state: not decided.

# Components

React 19 components in the Next.js App Router of `frontend/`. For state see `references/state-management.md`. For forms see `references/forms-validation.md`.

| ID | Impact | Rule |
|---|---|---|
| `comp-server-first` | HIGH | Write a component as a Server Component. Add `'use client'` only for state, event handlers, effects or browser APIs. |
| `comp-client-leaf` | HIGH | Put `'use client'` on the smallest component that needs it. |
| `comp-serializable-props` | MEDIUM | Pass only serializable props from a Server Component to a Client Component. |
| `comp-ref-prop` | MEDIUM | Take `ref` as a prop. Do not use `forwardRef` in a new component. |
| `comp-default-parameters` | MEDIUM | Set a default of a prop with an ES6 default parameter, not with `defaultProps`. |
| `comp-context-provider` | MEDIUM | Render a context as `<Context value={...}>`, in a Client Component that takes `children`. |

## `comp-server-first`: Write a component as a Server Component. Add `'use client'` only for state, event handlers, effects or browser APIs.

**Impact:** HIGH. Each Client Component adds its code to the browser bundle, and a Server Component can read data and keep secrets on the server.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/server-and-client-components

**Incorrect (a client directive on a component that only shows data):**

```tsx
'use client'
export default function BookingRow({ booking }: { booking: Booking }) {
  return <li>{booking.guestName}</li>
}
```

**Correct (no directive; it has no state and no handler):**

```tsx
export default function BookingRow({ booking }: { booking: Booking }) {
  return <li>{booking.guestName}</li>
}
```

## `comp-client-leaf`: Put `'use client'` on the smallest component that needs it.

**Impact:** HIGH. The directive makes the file and all its imports and child components part of the client bundle. At the top of a page, it moves the whole page to the client.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/server-and-client-components

**Incorrect (the page is the client boundary):**

```tsx
// app/page.tsx
'use client'
import { BookingList } from './booking-list'
import { useState } from 'react'
```

**Correct (the page stays on the server; the interactive part is a leaf):**

```tsx
// app/page.tsx (Server Component)
import { BookingList } from './booking-list'
import { DayPicker } from './day-picker' // has 'use client' as its first line
```

## `comp-serializable-props`: Pass only serializable props from a Server Component to a Client Component.

**Impact:** MEDIUM. React cannot send a function or a class instance across the boundary.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/getting-started/server-and-client-components

**Incorrect (a function from the server as a prop):**

```tsx
<DayPicker format={(d: Date) => d.toISOString()} />
```

**Correct (plain data):**

```tsx
<DayPicker day={booking.day} />
```

## `comp-ref-prop`: Take `ref` as a prop. Do not use `forwardRef` in a new component.

**Impact:** MEDIUM. In React 19 a function component receives `ref` as a prop, and `forwardRef` is no longer needed. The React team plans to deprecate it.

**Evidence:** user, 2026-12-16, https://react.dev/blog/2024/12/05/react-19

**Incorrect (the React 18 form):**

```tsx
const Field = forwardRef<HTMLInputElement, Props>((props, ref) => (
  <input ref={ref} {...props} />
))
```

**Correct (React 19):**

```tsx
function Field({ ref, ...props }: Props & { ref?: React.Ref<HTMLInputElement> }) {
  return <input ref={ref} {...props} />
}
```

## `comp-default-parameters`: Set a default of a prop with an ES6 default parameter, not with `defaultProps`.

**Impact:** MEDIUM. React 19 removes `defaultProps` from function components, so the default is not applied.

**Evidence:** user, 2026-12-16, https://react.dev/blog/2024/04/25/react-19-upgrade-guide

**Incorrect (removed in React 19):**

```tsx
function Seats({ count }: { count?: number }) { ... }
Seats.defaultProps = { count: 2 }
```

**Correct (a default parameter):**

```tsx
function Seats({ count = 2 }: { count?: number }) { ... }
```

## `comp-context-provider`: Render a context as `<Context value={...}>`, in a Client Component that takes `children`.

**Impact:** MEDIUM. React 19 uses the context as the provider, and the React team plans to deprecate `<Context.Provider>`. A Server Component does not support context, so the provider must be a Client Component.

**Evidence:** user, 2026-12-16, https://react.dev/blog/2024/12/05/react-19, https://nextjs.org/docs/15/app/getting-started/server-and-client-components

**Incorrect (`.Provider`):**

```tsx
<ThemeContext.Provider value="dark">{children}</ThemeContext.Provider>
```

**Correct (the context is the provider; the file has `'use client'`):**

```tsx
'use client'
export function ThemeProvider({ children }: { children: React.ReactNode }) {
  return <ThemeContext value="dark">{children}</ThemeContext>
}
```

## Open

- The folder layout of components (by route, or a shared `components/` folder), the file names, and the use of a `src/` folder: not decided. No code exists.
- The design system and Storybook: none. Tailwind CSS 4.1.4 is the only styling tool in the manifest. The `styling` topic was not kept, so no rule covers its v4 forms.

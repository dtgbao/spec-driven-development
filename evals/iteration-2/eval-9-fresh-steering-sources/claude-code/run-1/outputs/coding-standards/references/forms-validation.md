# Forms and validation

The booking form and its validation in `frontend/`, and its link to the Pydantic models of the API. For errors see `references/error-handling.md`.

| ID | Impact | Rule |
|---|---|---|
| `form-validate-on-server` | HIGH | Validate the input of a form on the server. HTML attributes are only a help for the user. |
| `form-action-prop` | MEDIUM | Submit a form with `<form action={fn}>` and `useActionState`. |

## `form-validate-on-server`: Validate the input of a form on the server. HTML attributes are only a help for the user.

**Impact:** HIGH. A Server Action is a public endpoint, so a client check does not protect it. A guest can send any `FormData`.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/guides/forms, https://nextjs.org/docs/15/app/guides/authentication

**Incorrect (only `required` and `min` in the markup):**

```tsx
<input name="guests" type="number" min={1} required />
// the action uses formData.get('guests') as it is
```

**Correct (the action parses the data and returns the field errors; the docs use a schema library, see Open):**

```ts
'use server'
export async function createBooking(prev: unknown, formData: FormData) {
  const parsed = schema.safeParse({ guests: formData.get('guests') })
  if (!parsed.success) {
    return { errors: parsed.error.flatten().fieldErrors }
  }
  // call the API with parsed.data
}
```

## `form-action-prop`: Submit a form with `<form action={fn}>` and `useActionState`.

**Impact:** MEDIUM. React 19 runs the function in a Transition, tracks the pending state, shows an error through the Error Boundary and resets the uncontrolled fields. The `onSubmit` form needs `preventDefault`, a pending flag and a controlled value for each field.

**Evidence:** user, 2026-12-16, https://react.dev/reference/react-dom/components/form, https://react.dev/reference/react/useActionState

**Incorrect (a hand-made submit):**

```tsx
const [pending, setPending] = useState(false)
<form onSubmit={async e => { e.preventDefault(); setPending(true); await send(new FormData(e.currentTarget)); setPending(false) }}>
```

**Correct (the form of the docs):**

```tsx
'use client'
const [state, formAction, pending] = useActionState(createBooking, initialState)

<form action={formAction}>
  <button disabled={pending}>Book</button>
  {state?.errors?.guests && <p>{state.errors.guests}</p>}
</form>
```

## Open

- The validation library of the Server Actions. The Next.js docs use Zod. It is not in `frontend/package.json`. Another way is to send the data to FastAPI and show its 422 errors, and the Pydantic models stay the single source. Not decided.
- The shape of the field errors that the API returns, and the form library (the docs use none): not decided.

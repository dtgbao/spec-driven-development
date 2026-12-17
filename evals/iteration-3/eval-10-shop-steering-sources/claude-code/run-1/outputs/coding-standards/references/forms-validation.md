# Forms and validation

The checkout form and its checks on the frontend and the backend.
Read [api-standards](api-standards.md) for the 422 body.

Applies to: `frontend/components/CheckoutForm.tsx`, `frontend/lib/address.ts`, `frontend/app/checkout/page.tsx`

| ID | Impact | Rule |
|---|---|---|
| `form-validate-in-lib` | HIGH | Check the fields with a pure `lib/` function, set `noValidate`, and submit only when no field has an error |
| `form-same-rules-both-sides` | HIGH | Treat a field that is blank after trimming as invalid in the frontend check and in the backend schema |
| `form-label-for-id` | MEDIUM | Pair each `label` `htmlFor` with an input of the same `id` |
| `form-error-placement` | MEDIUM | Show a field error below its field, and the backend `detail` above the form |

## `form-validate-in-lib`: Check the fields with a pure `lib/` function, set `noValidate`, and submit only when no field has an error (HIGH)

- Browser checks give text that the team does not control, and tests can not read it.
- A pure function returns a map of field to message, and a test calls it with plain data.

**Incorrect (only `required` attributes):**

```tsx
<form onSubmit={handleSubmit}>
  <input id="street" required />
```

**Correct (`frontend/lib/address.ts`, `frontend/components/CheckoutForm.tsx`):**

```tsx
const found = addressErrors(address);
setErrors(found);
if (Object.keys(found).length === 0) onSubmit(address);
```

## `form-same-rules-both-sides`: Treat a field that is blank after trimming as invalid in the frontend check and in the backend schema (HIGH)

- The frontend check helps the guest, and the backend check is the real guard.
- The backend schema `Field100` strips spaces and needs 1 to 100 characters.
- If the two disagree, the guest sees "Required" in one case and a 422 in the other.

**Incorrect (spaces pass the frontend check):**

```ts
if (a[key] === "") errors[key] = "Required";
```

**Correct (`frontend/lib/address.ts`):**

```ts
if (a[key].trim() === "") errors[key] = "Required";
```

## `form-label-for-id`: Pair each `label` `htmlFor` with an input of the same `id` (MEDIUM)

- A bare label is not tied to its input. A screen reader and `getByLabelText` both miss it.

**Incorrect (a label with no link):**

```tsx
<label>City</label>
<Input value={address.city} />
```

**Correct (`frontend/components/CheckoutForm.tsx`):**

```tsx
<label htmlFor={key}>{label}</label>
<Input id={key} value={address[key]} onChange={(e) => setAddress({ ...address, [key]: e.target.value })} />
```

## `form-error-placement`: Show a field error below its field, and the backend `detail` above the form (MEDIUM)

- The guest then sees which field to fix, and why the backend refused the form.

**Incorrect (an alert box):**

```tsx
window.alert(error);
```

**Correct (`frontend/app/checkout/page.tsx`):**

```tsx
{error && <p className="text-red-600">{error}</p>}
<CheckoutForm onSubmit={submit} />
```

# Forms and validation

The checkout form and the search form. The backend schema that validates the same fields is in `api-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `form-validate-both-sides` | HIGH | Validate on the client with a pure function, and keep the backend as the authority |
| `form-controlled-onsubmit` | MEDIUM | Use controlled inputs with an onSubmit handler that calls preventDefault and submits only without errors |
| `form-label-for-input` | MEDIUM | Pair each field with a label and an id, and show its error below it |

## `form-validate-both-sides`: Validate on the client with a pure function, and keep the backend as the authority

**Impact:** HIGH. `addressErrors` in `lib/address.ts` gives the shopper "Required" below the field before a request. The backend `ShippingAddress` still returns 422, because a request can skip the form. A field of only spaces counts as empty on both sides.

**Incorrect (a check inside the component, so a test must render it):**

```tsx
if (!address.street) setErrors({ street: "Street is needed" });
```

**Correct (a pure function that `lib/` tests directly):**

```ts
export function addressErrors(a: ShippingAddress): Partial<Record<keyof ShippingAddress, "Required">> {
  const errors: Partial<Record<keyof ShippingAddress, "Required">> = {};
  for (const key of Object.keys(a) as (keyof ShippingAddress)[]) {
    if (a[key].trim() === "") errors[key] = "Required";
  }
  return errors;
}
```

## `form-controlled-onsubmit`: Use controlled inputs with an onSubmit handler that calls preventDefault and submits only without errors

**Impact:** MEDIUM. `CheckoutForm` keeps its values in `useState`, sets `noValidate` so the browser shows no popup, and calls `onSubmit` only when `addressErrors` is empty. React 19 prefers the `action` prop for new forms, and `onSubmit` is still supported. The repository uses one form style, and no form library.

**Incorrect (the browser validation popup and no error state):**

```tsx
<form onSubmit={handleSubmit}>
  <input required value={address.street} ... />
```

**Correct (`noValidate`, our own errors, a guarded submit):**

```tsx
function handleSubmit(event: React.FormEvent) {
  event.preventDefault();
  const found = addressErrors(address);
  setErrors(found);
  if (Object.keys(found).length === 0) onSubmit(address);
}

<form onSubmit={handleSubmit} noValidate className="grid gap-3">
```

## `form-label-for-input`: Pair each field with a label and an id, and show its error below it

**Impact:** MEDIUM. The tests find a field by its label (`getByLabelText("Street")`) and check the error inside the same wrapper. A placeholder is not a label.

**Incorrect (a placeholder and no label):**

```tsx
<Input placeholder="Street" value={address.street} onChange={...} />
```

**Correct (`label htmlFor`, the same `id`, the error in the wrapper):**

```tsx
<div key={key} className="grid gap-1">
  <label htmlFor={key}>{label}</label>
  <Input id={key} value={address[key]} onChange={...} />
  {errors[key] && <p className="text-sm text-red-600">{errors[key]}</p>}
</div>
```

## Reference

- React, the form component: https://react.dev/reference/react-dom/components/form
- Testing Library, query priority: https://testing-library.com/docs/queries/about

# Forms and validation

The checkout form and its checks, on the client and on the server. For the server schema read api-standards.md. For error display read error-handling.md.

| ID | Impact | Rule |
|---|---|---|
| `form-validate-both` | HIGH | Check a form on the client with a `lib/` function, and keep the Pydantic schema as the authority |
| `form-custom-validation-message` | MEDIUM | Turn browser validation off with `noValidate` and show "Required" below the field |
| `form-label-matches-key` | MEDIUM | Give each field a label and an `id` equal to its API key |

## `form-validate-both`: Check a form on the client with a `lib/` function, and keep the Pydantic schema as the authority

**Impact:** HIGH. The client check gives an instant message. The server check cannot be skipped, because a request can come from anywhere. The two must trim the same way.

**Evidence:** `frontend/lib/address.ts:3-9`, `backend/app/schemas.py:9`, `frontend/app/checkout/page.tsx:9-13`, `.specs/shop-core/design.md:300`

**Incorrect (a check only in the component, with no server check, or a different rule on each side):**

```tsx
if (!address.street) { setErrors({ street: "Required" }); return; }
```

**Correct (a pure function in `lib/`, and the same trim and the same "empty" on the server):**

```ts
if (a[key].trim() === "") errors[key] = "Required";
```

```python
Field100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
```

When the server still refuses, the page shows its `detail` above the form.

## `form-custom-validation-message`: Turn browser validation off with `noValidate` and show "Required" below the field

**Impact:** MEDIUM. The browser's own bubbles differ by browser and cannot be tested in jsdom. The design and the tests expect the text "Required" below the field.

**Evidence:** `frontend/components/CheckoutForm.tsx:23-28`, `frontend/components/CheckoutForm.tsx:31`, `frontend/components/CheckoutForm.tsx:40`, `frontend/tests/checkout-form.test.tsx:22-27`, https://react.dev/reference/react-dom/components/form

**Incorrect (a browser `required` attribute):**

```tsx
<Input id="street" required />
```

**Correct (`onSubmit` with `preventDefault`, a check, and a message in a `<p>` under the field):**

```tsx
<form onSubmit={handleSubmit} noValidate className="grid gap-3">
  ...
  {errors[key] && <p className="text-sm text-red-600">{errors[key]}</p>}
```

The React docs call `action` the preferred API for forms in React 19. They keep `onSubmit` and do not deprecate it. This form stays with `onSubmit` because the form passes a plain callback prop, which a jsdom test can call.

## `form-label-matches-key`: Give each field a label and an `id` equal to its API key

**Impact:** MEDIUM. The tests find a field with `getByLabelText`, and the JSON body is built from the same keys. A mismatch breaks both.

**Evidence:** `frontend/components/CheckoutForm.tsx:9-15`, `frontend/components/CheckoutForm.tsx:34-36`, `frontend/tests/checkout-form.test.tsx:16`

**Incorrect (an `id` that is not the API key, and no `htmlFor`):**

```tsx
<span>Street</span>
<Input id="street-field" />
```

**Correct (one `FIELDS` list of `[key, label]`, and `htmlFor` with `id` set to the key):**

```tsx
const FIELDS: [keyof ShippingAddress, string][] = [["full_name", "Full name"], ["street", "Street"], ...];

<label htmlFor={key}>{label}</label>
<Input id={key} value={address[key]} onChange={...} />
```

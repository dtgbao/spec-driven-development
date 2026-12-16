# Forms and validation

Form fields, checks and error display. Backend schemas are in `api-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `form-validate-both-sides` | HIGH | Check each field in the frontend for fast feedback. Check it again in the backend schema. The backend is the authority. |
| `form-block-submit` | MEDIUM | Call the submit handler only when `lib/` finds no error. |
| `form-field-markup` | MEDIUM | Give each field a `<label htmlFor>`, an `id` and an error `<p>` below it. Set `noValidate` on the form. |
| `form-search-get` | MEDIUM | Make the search a plain GET `<form action="/">`. Use no client state. |

## `form-validate-both-sides`: Check each field in the frontend for fast feedback. Check it again in the backend schema. The backend is the authority.

**Impact:** HIGH. A client check alone is bypassed by any HTTP call. A backend check alone gives a slow round trip for a blank field.
**Evidence:** `frontend/lib/address.ts:3-9`, `backend/app/schemas.py:9`, `backend/app/schemas.py:21-26`

**Incorrect (client only):**

```ts
if (a.city.trim() === "") errors.city = "Required";
// backend: city: str
```

**Correct (same rule, both sides):**

```ts
if (a[key].trim() === "") errors[key] = "Required";
```

```python
Field100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
city: Field100
```

## `form-block-submit`: Call the submit handler only when `lib/` finds no error.

**Impact:** MEDIUM. A bad address must not reach the backend.
**Evidence:** `frontend/components/CheckoutForm.tsx:23-28`, `frontend/tests/checkout-form.test.tsx`

**Incorrect (always submit):**

```tsx
event.preventDefault();
onSubmit(address);
```

**Correct (check first):**

```tsx
event.preventDefault();
const found = addressErrors(address);
setErrors(found);
if (Object.keys(found).length === 0) onSubmit(address);
```

## `form-field-markup`: Give each field a `<label htmlFor>`, an `id` and an error `<p>` below it. Set `noValidate` on the form.

**Impact:** MEDIUM. Tests find a field by its label and read the error in the same container. A field without a label breaks both.
**Evidence:** `frontend/components/CheckoutForm.tsx:31-42`

**Incorrect (placeholder as label, native validation):**

```tsx
<form onSubmit={handleSubmit}>
  <Input placeholder="City" required />
```

**Correct (label, error below, `noValidate`):**

```tsx
<form onSubmit={handleSubmit} noValidate className="grid gap-3">
  <div className="grid gap-1">
    <label htmlFor={key}>{label}</label>
    <Input id={key} value={address[key]} onChange={...} />
    {errors[key] && <p className="text-sm text-red-600">{errors[key]}</p>}
  </div>
```

## `form-search-get`: Make the search a plain GET `<form action="/">`. Use no client state.

**Impact:** MEDIUM. The catalog page is a server component and reads `q` from the URL. A GET form needs no client code and the result has a shareable URL.
**Evidence:** `frontend/components/SearchForm.tsx:4-11`, `frontend/app/page.tsx:6-8`

**Incorrect (client state and a fetch):**

```tsx
const [q, setQ] = useState("");
<form onSubmit={() => fetch(`/api/products?q=${q}`)}>
```

**Correct (GET form):**

```tsx
<form action="/" method="get" className="flex gap-2">
  <Input name="q" defaultValue={q} placeholder="Search products" aria-label="Search" />
```

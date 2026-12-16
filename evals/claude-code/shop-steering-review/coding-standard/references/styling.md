# Styling

Tailwind 4 and shadcn in the frontend. Component layout is in `components.md`.

| ID | Impact | Rule |
|---|---|---|
| `style-tailwind-utilities` | MEDIUM | Style with Tailwind utility classes. Add no CSS file, no CSS module and no inline `style`. |
| `style-cn-merge` | MEDIUM | Join class names with `cn()` from `@/lib/utils`. |
| `style-cva-variants` | MEDIUM | Put variants of a primitive in its `cva` definition. Do not choose classes in the caller. |
| `style-page-layout` | LOW | Wrap each page in `<main className="mx-auto grid max-w-3xl gap-4 p-6">`. Use `text-2xl font-semibold` for the `h1`. |
| `style-neutral-palette` | LOW | Use the `neutral` scale for gray. Use `red-600` for errors and out-of-stock text. |

## `style-tailwind-utilities`: Style with Tailwind utility classes. Add no CSS file, no CSS module and no inline `style`.

**Impact:** MEDIUM. `globals.css` holds one line, `@import "tailwindcss"`. There is no Tailwind config file. A second styling method splits the design.
**Evidence:** `frontend/app/globals.css:1`, `frontend/components.json:7-9`

**Incorrect (inline style):**

```tsx
<div style={{ border: "1px solid #ccc", padding: 12 }}>
```

**Correct (utilities):**

```tsx
<li key={p.id} className="rounded-md border p-3">
```

## `style-cn-merge`: Join class names with `cn()` from `@/lib/utils`.

**Impact:** MEDIUM. `cn()` runs `tailwind-merge`. A caller class then wins over a default class. String joins leave both.
**Evidence:** `frontend/lib/utils.ts:4-6`, `frontend/components/ui/input.tsx:6-12`

**Incorrect (string join):**

```tsx
<input className={"h-9 rounded-md border " + className} />
```

**Correct (`cn`):**

```tsx
<input className={cn("flex h-9 w-full rounded-md border border-neutral-300", className)} />
```

## `style-cva-variants`: Put variants of a primitive in its `cva` definition. Do not choose classes in the caller.

**Impact:** MEDIUM. Variants in one place keep buttons equal across pages.
**Evidence:** `frontend/components/ui/button.tsx`, `frontend/components/CartView.tsx:22-23`

**Incorrect (caller builds the look):**

```tsx
<Button className="border border-neutral-300 bg-white text-xs">-</Button>
```

**Correct (caller picks the variant):**

```tsx
<Button variant="outline" size="sm">-</Button>
```

## `style-page-layout`: Wrap each page in `<main className="mx-auto grid max-w-3xl gap-4 p-6">`. Use `text-2xl font-semibold` for the `h1`.

**Impact:** LOW. All pages have the same width and spacing.
**Evidence:** `frontend/app/page.tsx:10`, `frontend/app/cart/page.tsx:26-27`, `frontend/app/orders/page.tsx:17-18`

**Incorrect (new width):**

```tsx
<main className="container p-10">
  <h1 className="text-4xl font-bold">Orders</h1>
```

**Correct (shared wrapper):**

```tsx
<main className="mx-auto grid max-w-3xl gap-4 p-6">
  <h1 className="text-2xl font-semibold">Orders</h1>
```

## `style-neutral-palette`: Use the `neutral` scale for gray. Use `red-600` for errors and out-of-stock text.

**Impact:** LOW. `components.json` sets `baseColor` to `neutral`. Other grays do not match the primitives.
**Evidence:** `frontend/components.json:8`, `frontend/components/ProductList.tsx:13-16`, `frontend/components/CheckoutForm.tsx:40`

**Incorrect (other gray, other red):**

```tsx
<div className="text-gray-500">{p.category}</div>
```

**Correct (neutral, red-600):**

```tsx
<div className="text-sm text-neutral-500">{p.category}</div>
{p.stock === 0 && <div className="text-red-600">Out of stock</div>}
```

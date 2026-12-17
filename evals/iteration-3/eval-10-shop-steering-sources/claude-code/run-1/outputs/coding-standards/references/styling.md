# Styling

Tailwind CSS 4 setup and the class names of the pages.
Read [components](components.md) for the shadcn primitives.

Applies to: `frontend/app/globals.css`, `frontend/postcss.config.mjs`, `frontend/app/**/*.tsx`, `frontend/components/**/*.tsx`

| ID | Impact | Rule |
|---|---|---|
| `style-tailwind-v4-import` | HIGH | Import Tailwind with `@import "tailwindcss";` in `globals.css`, load it through `@tailwindcss/postcss`, and add no `tailwind.config.js` |
| `style-utility-classes` | MEDIUM | Style with Tailwind utility classes in `className`, and add no CSS module and no inline `style` |
| `style-page-shell` | MEDIUM | Wrap each page in `main` with `mx-auto max-w-3xl p-6`, and a `h1` with `text-2xl font-semibold` |
| `style-error-text` | LOW | Show an error in `<p className="text-red-600">`, and add `text-sm` for a field error |

## `style-tailwind-v4-import`: Import Tailwind with `@import "tailwindcss";` in `globals.css`, load it through `@tailwindcss/postcss`, and add no `tailwind.config.js` (HIGH)

- Tailwind 4 removed the `@tailwind` directives, and the old setup renders no styles.
- A JS config file is no longer found by itself in v4.
- `components.json` leaves `tailwind.config` empty for the same reason.

**Incorrect (the v3 setup):**

```css
@tailwind base;
@tailwind components;
@tailwind utilities;
```

**Correct (`frontend/app/globals.css`, `frontend/postcss.config.mjs`):**

```css
@import "tailwindcss";
```

```js
const config = { plugins: { "@tailwindcss/postcss": {} } };
```

## `style-utility-classes`: Style with Tailwind utility classes in `className`, and add no CSS module and no inline `style` (MEDIUM)

- `globals.css` holds only the Tailwind import. A second style system makes a change hard to find.

**Incorrect (an inline style):**

```tsx
<ul style={{ display: "grid", gap: 12 }}>
```

**Correct (`frontend/components/ProductList.tsx`):**

```tsx
<ul className="grid gap-3">
```

## `style-page-shell`: Wrap each page in `main` with `mx-auto max-w-3xl p-6`, and a `h1` with `text-2xl font-semibold` (MEDIUM)

- Pages that stack their parts add `grid gap-4`.
- A page with another width looks out of place beside the others.

**Incorrect (another width):**

```tsx
<main className="max-w-xl p-2">
```

**Correct (`frontend/app/cart/page.tsx`):**

```tsx
<main className="mx-auto grid max-w-3xl gap-4 p-6">
  <h1 className="text-2xl font-semibold">Your cart</h1>
```

## `style-error-text`: Show an error in `<p className="text-red-600">`, and add `text-sm` for a field error (LOW)

- One color for errors lets a guest find them at once.

**Incorrect (another color):**

```tsx
<p className="text-orange-500">{error}</p>
```

**Correct (`frontend/components/CheckoutForm.tsx`):**

```tsx
{errors[key] && <p className="text-sm text-red-600">{errors[key]}</p>}
```

## Reference

- Tailwind CSS, Install with Next.js: https://tailwindcss.com/docs/installation/framework-guides/nextjs
- Tailwind CSS, Upgrade guide: https://tailwindcss.com/docs/upgrade-guide

# Components

Layout and props of the React components in `frontend/components/`.
Read [rendering](rendering.md) for server and client files, and [styling](styling.md) for class names.

Applies to: `frontend/components/**/*.tsx`, `frontend/app/**/*.tsx`

| ID | Impact | Rule |
|---|---|---|
| `comp-page-passes-props` | HIGH | Fetch data in the page, and pass it as props to one component in `components/` |
| `comp-ui-primitives` | HIGH | Build buttons, inputs and cards from `@/components/ui/*`, and merge class names with `cn()` |
| `comp-empty-state` | MEDIUM | Start a list component with an early return for the empty list, with its fixed text |

## `comp-page-passes-props`: Fetch data in the page, and pass it as props to one component in `components/` (HIGH)

- A component that fetches needs a network in each test.
- A component that takes props renders from data, and a page test is not needed.
- A component that owns one user action, such as `AddToCartButton`, may call `api()` for that action.
- A component gets callbacks such as `onQuantity` and `onRemove` from the page, and holds no cart state.

**Incorrect (the list fetches its own data):**

```tsx
export async function ProductList() {
  const products = await api<Product[]>("/products");
  ...
}
```

**Correct (`frontend/app/page.tsx`):**

```tsx
const products = await api<Product[]>(`/products?q=${encodeURIComponent(q)}`);
return (
  <main className="mx-auto grid max-w-3xl gap-4 p-6">
    <ProductList products={products} />
  </main>
);
```

## `comp-ui-primitives`: Build buttons, inputs and cards from `@/components/ui/*`, and merge class names with `cn()` (HIGH)

- A hand-made button drifts from the shadcn style and its disabled state.
- Add a new primitive with the shadcn CLI, so the aliases of `components.json` apply.
- `cn()` joins class names and lets the last Tailwind class win.

**Incorrect (a hand-styled button):**

```tsx
<button className="rounded bg-black px-4 py-2 text-white" onClick={add}>Add to cart</button>
```

**Correct (`frontend/components/AddToCartButton.tsx`):**

```tsx
<Button disabled={stock === 0} onClick={add}>
  Add to cart
</Button>
```

## `comp-empty-state`: Start a list component with an early return for the empty list, with its fixed text (MEDIUM)

- An empty `<ul>` shows nothing, and the guest sees a blank page.
- The tests look for the text: "No products found", "Your cart is empty" and "No orders yet".

**Incorrect (an empty list is drawn):**

```tsx
return <ul>{orders.map((o) => <li key={o.id}>...</li>)}</ul>;
```

**Correct (`frontend/components/OrderList.tsx`):**

```tsx
if (orders.length === 0) return <p>No orders yet</p>;
```

## Reference

- shadcn/ui, components.json: https://ui.shadcn.com/docs/components-json

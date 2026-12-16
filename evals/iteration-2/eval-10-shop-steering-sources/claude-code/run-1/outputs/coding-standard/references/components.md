# Components

How React components in `frontend/components/` are built. For server and client use read rendering.md. For form components read forms-validation.md.

| ID | Impact | Rule |
|---|---|---|
| `comp-props-not-fetch` | MEDIUM | Give a display component its data as props, and let the page fetch |
| `comp-ui-primitives` | MEDIUM | Use `Button` and `Input` from `components/ui/`, and merge classes with `cn` |
| `comp-list-keys` | MEDIUM | Key a list item by a stable ID from the data |
| `comp-empty-state` | MEDIUM | Return an empty-state line first when a list component has no items |
| `comp-aria-label-symbol-buttons` | LOW | Give a button that shows only a symbol an `aria-label` |

## `comp-props-not-fetch`: Give a display component its data as props, and let the page fetch

**Impact:** MEDIUM. A component that fetches needs a mocked client in each test. With props, a test renders it in jsdom with a fixture.

**Evidence:** `frontend/components/CartView.tsx:7-13`, `frontend/app/cart/page.tsx:29-37`, `.specs/shop-core/design.md:203`

**Incorrect (a list component that loads its own data):**

```tsx
export function OrderList() {
  const [orders, setOrders] = useState<Order[]>([]);
  useEffect(() => { api<Order[]>("/orders").then(setOrders); }, []);
  ...
}
```

**Correct (the page loads, and the component shows what it gets; actions go up as callbacks):**

```tsx
export function CartView({ cart, onQuantity, onRemove }: Props) { ... }
```

`AddToCartButton` is the one exception. It is a leaf that makes its own request and shows its own message, as the design says.

## `comp-ui-primitives`: Use `Button` and `Input` from `components/ui/`, and merge classes with `cn`

**Impact:** MEDIUM. A raw `<button>` has no shared look, no variants and no disabled style. The primitives are the one place for them.

**Evidence:** `frontend/components/CheckoutForm.tsx:4-5`, `frontend/components/ui/button.tsx:27-37`, `frontend/components.json:13-19`

**Incorrect (a raw element with long classes):**

```tsx
<button className="rounded-md bg-neutral-900 px-4 py-2 text-white">Place order</button>
```

**Correct (the primitive, with a `variant` or a `size`):**

```tsx
import { Button } from "@/components/ui/button";

<Button variant="outline" size="sm" onClick={...}>Remove</Button>
```

Merge class names with `cn()` from `@/lib/utils`, which joins `clsx` and `tailwind-merge`.

## `comp-list-keys`: Key a list item by a stable ID from the data

**Impact:** MEDIUM. An index key mixes up the rows when a list reorders, for example when the newest order moves to the top.

**Evidence:** `frontend/components/CartView.tsx:19`, `frontend/components/OrderList.tsx:9`, https://react.dev/learn/rendering-lists

**Incorrect (the index as the key):**

```tsx
{orders.map((o, i) => <li key={i}>...</li>)}
```

**Correct (the ID of the row; for a cart line it is `product_id`):**

```tsx
{orders.map((o) => <li key={o.id}>...</li>)}
```

## `comp-empty-state`: Return an empty-state line first when a list component has no items

**Impact:** MEDIUM. An empty `<ul>` shows nothing, and the shopper cannot tell an empty cart from a broken page. The tests look for the exact text.

**Evidence:** `frontend/components/ProductList.tsx:6`, `frontend/components/CartView.tsx:14`, `frontend/components/OrderList.tsx:5`, `frontend/tests/cart-view.test.tsx:23-26`

**Incorrect (map over an empty list):**

```tsx
return <ul>{orders.map((o) => <li key={o.id}>...</li>)}</ul>;
```

**Correct (the texts "No products found", "Your cart is empty" and "No orders yet" come from the design):**

```tsx
if (orders.length === 0) return <p>No orders yet</p>;
```

Change a visible text only together with its test and with the design.

## `comp-aria-label-symbol-buttons`: Give a button that shows only a symbol an `aria-label`

**Impact:** LOW. A button with `-` or `+` has no name for a screen reader, and a test cannot find it by role and name.

**Evidence:** `frontend/components/CartView.tsx:25`, `frontend/components/CartView.tsx:35`, `frontend/components/SearchForm.tsx:7`

**Incorrect (a bare symbol):**

```tsx
<Button variant="outline" size="sm" onClick={...}>-</Button>
```

**Correct (the label names the action and the product):**

```tsx
<Button variant="outline" size="sm" aria-label={`Decrease ${l.name}`} onClick={...}>
  -
</Button>
```

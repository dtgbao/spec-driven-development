# Components

Layout and props of React components in `frontend/components/`. Styling is in `styling.md`. Server and client choice is in `rendering.md`.

| ID | Impact | Rule |
|---|---|---|
| `comp-props-not-fetch` | HIGH | Give a component its data and its callbacks as props. Fetch in the page. |
| `comp-shadcn-primitives` | MEDIUM | Build UI from the shadcn primitives in `components/ui/`. Add new ones with the shadcn CLI. |
| `comp-label-symbol-buttons` | MEDIUM | Give each button with a symbol as text an `aria-label` that names the product. |
| `comp-named-exports` | LOW | Use one named export for each component file. The file name is the component name in PascalCase. |

## `comp-props-not-fetch`: Give a component its data and its callbacks as props. Fetch in the page.

**Impact:** HIGH. A component that fetches needs a network in its test. A component with props renders in jsdom with plain data.
**Evidence:** `frontend/components/CartView.tsx:7-12`, `frontend/app/cart/page.tsx:25-35`, `.specs/shop-core/design.md:287`

**Incorrect (fetch inside the component):**

```tsx
export function OrderList() {
  const [orders, setOrders] = useState<Order[]>([]);
  useEffect(() => { api<Order[]>("/orders").then(setOrders); }, []);
  ...
}
```

**Correct (page fetches, component takes props):**

```tsx
export function OrderList({ orders }: { orders: Order[] }) {
  if (orders.length === 0) return <p>No orders yet</p>;
  ...
}
```

## `comp-shadcn-primitives`: Build UI from the shadcn primitives in `components/ui/`. Add new ones with the shadcn CLI.

**Impact:** MEDIUM. A raw `<button>` or `<input>` skips the shared variants and sizes. Looks then drift between pages.
**Evidence:** `frontend/components.json`, `frontend/components/CheckoutForm.tsx:4-5`, `frontend/components/ui/button.tsx`

**Incorrect (raw element with local classes):**

```tsx
<button className="h-9 rounded bg-black px-4 text-white">Place order</button>
```

**Correct (primitive):**

```tsx
import { Button } from "@/components/ui/button";

<Button type="submit">Place order</Button>
```

## `comp-label-symbol-buttons`: Give each button with a symbol as text an `aria-label` that names the product.

**Impact:** MEDIUM. A button that shows `-` or `+` has no name for a screen reader. The tests also find it by its label.
**Evidence:** `frontend/components/CartView.tsx:25`, `frontend/components/CartView.tsx:35`, `frontend/tests/cart-view.test.tsx`

**Incorrect (no label):**

```tsx
<Button variant="outline" size="sm" onClick={...}>-</Button>
```

**Correct (label with the product name):**

```tsx
<Button variant="outline" size="sm" aria-label={`Decrease ${l.name}`} onClick={...}>
  -
</Button>
```

## `comp-named-exports`: Use one named export for each component file. The file name is the component name in PascalCase.

**Impact:** LOW. A named export keeps one name for each component in imports and in tests. Pages and layouts stay default exports, because Next.js needs that.
**Evidence:** `frontend/components/ProductList.tsx:5`, `frontend/components/SearchForm.tsx:4`

**Incorrect (default export):**

```tsx
export default function ProductList({ products }: { products: Product[] }) { ... }
```

**Correct (named export):**

```tsx
export function ProductList({ products }: { products: Product[] }) { ... }
```

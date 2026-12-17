# Frontend code conventions

Imports, file names and where logic lives in `frontend/`.
Read [state-management](../state-management.md) for the `api()` helper, and [components](../components.md) for component layout.

Applies to: `frontend/app/**/*.tsx`, `frontend/components/**/*.tsx`, `frontend/lib/**/*.ts`

| ID | Impact | Rule |
|---|---|---|
| `fe-code-money-cents` | CRITICAL | Parse each money string to integer cents with `toCents`, add up cents, and format with `formatUsd` |
| `fe-code-money-owner` | HIGH | Compute line subtotals and the cart total in the frontend, and show the order total that the backend sent |
| `fe-code-logic-in-lib` | HIGH | Put price, cart, address and API logic in `frontend/lib/`, and import it from components |
| `fe-code-alias-imports` | MEDIUM | Import project modules with the `@/` alias, never with `../` paths |
| `fe-code-file-names` | LOW | Name component files in PascalCase, shadcn files in lowercase, and `lib/` files in lowercase |

## `fe-code-money-cents`: Parse each money string to integer cents with `toCents`, add up cents, and format with `formatUsd` (CRITICAL)

- Float math gives wrong totals. `0.10 + 0.20` is `0.30000000000000004`.
- The backend sends money as a decimal string, so `toCents` reads the string and never a float.

**Incorrect (float math on the price):**

```ts
const subtotal = Number(line.unit_price) * line.quantity;
```

**Correct (`frontend/lib/cart.ts`):**

```ts
export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
export const cartTotal = (lines: CartLine[]) => lines.reduce((sum, l) => sum + lineSubtotal(l), 0);
```

## `fe-code-money-owner`: Compute line subtotals and the cart total in the frontend, and show the order total that the backend sent (HIGH)

- Each number has one owner. Two owners drift apart when a rule changes.
- The cart is not an order yet, so the frontend adds it up. The backend sets the order total in `checkout`.

**Incorrect (the frontend adds up an order):**

```tsx
<p>{formatUsd(cartTotal(order.lines))}</p>
```

**Correct (`frontend/components/OrderConfirmation.tsx`):**

```tsx
<p>{`Order #${order.id} confirmed. Total: ${formatUsd(toCents(order.total))}`}</p>
```

## `fe-code-logic-in-lib`: Put price, cart, address and API logic in `frontend/lib/`, and import it from components (HIGH)

- Logic inside a component can only be tested by rendering it.
- A function in `lib/` is tested with plain inputs, as `cart.test.ts` does.

**Incorrect (the sum inside the component):**

```tsx
const total = cart.lines.reduce((sum, l) => sum + toCents(l.unit_price) * l.quantity, 0);
```

**Correct (`frontend/components/CartView.tsx`):**

```tsx
import { cartTotal, lineSubtotal } from "@/lib/cart";
...
<p className="font-semibold">Total: {formatUsd(cartTotal(cart.lines))}</p>
```

## `fe-code-alias-imports`: Import project modules with the `@/` alias, never with `../` paths (MEDIUM)

- A relative path breaks when the file moves.
- Both `tsconfig.json` and `vitest.config.ts` define `@` as the `frontend/` root, so tests use it too.

**Incorrect (a relative path):**

```ts
import { api } from "../../lib/api";
```

**Correct (the alias):**

```ts
import { api } from "@/lib/api";
import type { Cart } from "@/lib/types";
```

## `fe-code-file-names`: Name component files in PascalCase, shadcn files in lowercase, and `lib/` files in lowercase (LOW)

- A name that does not match its neighbours is hard to find.
- A component file exports one component with the same name, such as `ProductList.tsx`.

**Incorrect (a kebab-case component file):**

```
frontend/components/product-list.tsx
```

**Correct (the layout of `frontend/`):**

```
frontend/components/ProductList.tsx
frontend/components/ui/button.tsx
frontend/lib/money.ts
```

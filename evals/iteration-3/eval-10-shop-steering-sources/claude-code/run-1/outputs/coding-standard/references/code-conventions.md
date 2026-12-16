# Code conventions

Names, file layout and exports for `backend/app/` and `frontend/`. The money rules of the other layers are in `api-standards.md`, `data-access.md` and `state-management.md`.

| ID | Impact | Rule |
|---|---|---|
| `code-money-one-owner` | CRITICAL | Compute each money total in one place and show it from there |
| `code-feature-modules` | MEDIUM | Put each backend feature in its own router module and register it in main.py |
| `code-wire-snake-case` | MEDIUM | Keep the snake_case keys of the API in the frontend types |
| `code-import-alias` | MEDIUM | Import across frontend folders with the @/ alias |
| `code-named-exports` | LOW | Use named exports, and a default export only for Next.js route files |

## `code-money-one-owner`: Compute each money total in one place and show it from there

**Impact:** CRITICAL. Two owners of one number drift apart by a cent. The backend owns the price and the order total (a `Decimal` sum at checkout). The frontend owns the line subtotal and the cart total (integer cents). The frontend never recomputes a total that the backend stored.

**Incorrect (the frontend recomputes the order total with floats):**

```tsx
export function OrderConfirmation({ order }: { order: Order }) {
  const total = order.lines.reduce((sum, l) => sum + Number(l.unit_price) * l.quantity, 0);
  return <p>{`Order #${order.id} confirmed. Total: $${total.toFixed(2)}`}</p>;
}
```

**Correct (it shows the total that the backend stored):**

```tsx
export function OrderConfirmation({ order }: { order: Order }) {
  return <p>{`Order #${order.id} confirmed. Total: ${formatUsd(toCents(order.total))}`}</p>;
}
```

## `code-feature-modules`: Put each backend feature in its own router module and register it in main.py

**Impact:** MEDIUM. One module for each feature (`catalog`, `cart`, `checkout`, `orders`) keeps a route next to its helpers. `main.py` only builds the app. Shared parts stay in `db.py`, `models.py`, `schemas.py` and `session.py`.

**Incorrect (a route on the app object in main.py):**

```python
app = FastAPI()

@app.get("/cart")
def get_cart(...):
    ...
```

**Correct (the feature module owns its router and main.py includes it):**

```python
# backend/app/cart.py
router = APIRouter()

# backend/app/main.py
app = FastAPI()
app.include_router(catalog.router)
app.include_router(cart.router)
```

## `code-wire-snake-case`: Keep the snake_case keys of the API in the frontend types

**Impact:** MEDIUM. `frontend/lib/types.ts` mirrors the Pydantic schemas key for key. A camelCase layer adds a mapping step that tests do not cover.

**Incorrect (a renamed key needs a mapper):**

```ts
type CartLine = { productId: number; unitPrice: string; quantity: number };
```

**Correct (the keys match `CartLineOut`):**

```ts
export type CartLine = {
  product_id: number;
  name: string;
  unit_price: string;
  quantity: number;
  stock: number;
};
```

## `code-import-alias`: Import across frontend folders with the @/ alias

**Impact:** MEDIUM. `tsconfig.json` and `vitest.config.ts` both define `@`. A relative climb breaks when a file moves. A test imports its sibling `./fixtures` the one allowed way.

**Incorrect (a relative climb):**

```ts
import { api } from "../../lib/api";
```

**Correct (the alias):**

```ts
import { api } from "@/lib/api";
```

## `code-named-exports`: Use named exports, and a default export only for Next.js route files

**Impact:** LOW. A named export gives one import name for each component. Next.js needs a default export in `page.tsx`, `layout.tsx` and `not-found.tsx`.

**Incorrect (a default export in a component file):**

```tsx
export default function CartView({ cart, onQuantity, onRemove }: Props) { ... }
```

**Correct (a named export in `components/`, a default export in `app/`):**

```tsx
// components/CartView.tsx
export function CartView({ cart, onQuantity, onRemove }: Props) { ... }

// app/cart/page.tsx
export default function CartPage() { ... }
```

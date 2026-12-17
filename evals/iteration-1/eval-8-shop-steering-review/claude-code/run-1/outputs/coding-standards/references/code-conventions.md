# Code conventions

Module layout and money logic. Money rules for the API are in `api-standards.md`. Test names are in `testing-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `code-one-owner-per-total` | HIGH | Compute each total in one place only: the frontend owns line subtotal and cart total, the backend owns the order total. |
| `code-money-in-cents` | HIGH | In the frontend, do money math in integer cents. Parse the decimal string with `toCents`. Never use `parseFloat`. |
| `code-logic-in-lib` | MEDIUM | Put pure logic in `frontend/lib/`. Components only render. |
| `code-router-per-resource` | MEDIUM | Give each backend resource its own module with `router = APIRouter()`. Register it in `main.py`. |
| `code-alias-imports` | LOW | Import across frontend folders with `@/`. Import backend modules as `app.<module>`. No relative imports. |

## `code-one-owner-per-total`: Compute each total in one place only: the frontend owns line subtotal and cart total, the backend owns the order total.

**Impact:** HIGH. Two owners for one number drift apart. The cart page and the order record then show different totals.
**Evidence:** `.specs/shop-core/design.md:20`, `frontend/lib/cart.ts:4-5`, `backend/app/checkout.py:36-46`

**Incorrect (the backend sends a cart total that the frontend also computes):**

```python
class CartOut(BaseModel):
    lines: list[CartLineOut]
    total: Money
```

**Correct (the cart has lines only. The frontend sums them):**

```ts
export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
export const cartTotal = (lines: CartLine[]) => lines.reduce((sum, l) => sum + lineSubtotal(l), 0);
```

## `code-money-in-cents`: In the frontend, do money math in integer cents. Parse the decimal string with `toCents`. Never use `parseFloat`.

**Impact:** HIGH. Float math gives wrong sums: 0.10 plus 0.20 is not 0.30.
**Evidence:** `frontend/lib/money.ts:1-9`, `frontend/tests/cart.test.ts`

**Incorrect (float math):**

```ts
const total = lines.reduce((sum, l) => sum + parseFloat(l.unit_price) * l.quantity, 0);
```

**Correct (cents, then format at the edge):**

```ts
formatUsd(cartTotal(cart.lines)); // lines -> toCents(unit_price) * quantity -> "$57.48"
```

## `code-logic-in-lib`: Put pure logic in `frontend/lib/`. Components only render.

**Impact:** MEDIUM. Logic inside a component needs a render to test. Logic in `lib/` needs a plain function call.
**Evidence:** `frontend/lib/address.ts:3-9`, `frontend/lib/cart.ts`, `frontend/tests/address.test.ts`

**Incorrect (field check inside the component):**

```tsx
if (address.street.trim() === "") setErrors({ street: "Required" });
```

**Correct (pure function in `lib/`, called by the component):**

```ts
export function addressErrors(a: ShippingAddress): Partial<Record<keyof ShippingAddress, "Required">> {
  const errors: Partial<Record<keyof ShippingAddress, "Required">> = {};
  for (const key of Object.keys(a) as (keyof ShippingAddress)[]) {
    if (a[key].trim() === "") errors[key] = "Required";
  }
  return errors;
}
```

## `code-router-per-resource`: Give each backend resource its own module with `router = APIRouter()`. Register it in `main.py`.

**Impact:** MEDIUM. One big routes file hides which route owns which table.
**Evidence:** `backend/app/main.py:1-8`, `backend/app/cart.py:8`

**Incorrect (new route inside `main.py`):**

```python
@app.get("/wishlist")
def wishlist(): ...
```

**Correct (own module, registered in `main.py`):**

```python
from app import cart, catalog, checkout, orders

app.include_router(cart.router)
```

## `code-alias-imports`: Import across frontend folders with `@/`. Import backend modules as `app.<module>`. No relative imports.

**Impact:** LOW. Relative paths break when a file moves.
**Evidence:** `frontend/tsconfig.json`, `frontend/components/CartView.tsx:2-5`

**Incorrect (relative import):**

```ts
import { formatUsd } from "../../lib/money";
```

**Correct (alias):**

```ts
import { formatUsd, toCents } from "@/lib/money";
```

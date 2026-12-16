# Task 19: Show the cart with its total

Spec: .specs/shop-core
Kind: behavior

_Requirements: 10.1, 10.2, 10.3_
- 19.1 Write failing tests (TC-13, TC-14, TC-15, TC-16)
- 19.2 Add `CartView` with `onQuantity` and `onRemove`
- 19.3 Add the client page `/cart`
**Acceptance:** the cart shows "Total: $57.48", or "Your cart is empty" with no checkout link.
- _Design: Frontend Components; Frontend Logic; TC-13; TC-14; TC-15; TC-16_
- _Files: frontend/tests/cart-view.test.tsx, frontend/components/CartView.tsx, frontend/app/cart/page.tsx_
- _Verify: `cd frontend && npx vitest run tests/cart-view.test.tsx`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 19`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 19`

## Criteria

- 10.1 WHEN the shopper opens the cart page, THE frontend SHALL show each line with name, unit price, quantity and line subtotal.
- 10.2 WHEN the shopper opens the cart page, THE frontend SHALL show the cart total.
- 10.3 WHILE the cart is empty, THE cart page SHALL show "Your cart is empty" and no checkout button.

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-13 | S4 | Render the cart view with Tea Pot × 2 | its row shows "Tea Pot", "$22.49", quantity 2 and "$44.98" | 10.1 |
| TC-14 | S4 | Render the cart view with Coffee Mug × 1 and Tea Pot × 2 | "Total: $57.48" | 10.2 |
| TC-15 | S4 | Render the cart view with no line | "Your cart is empty" | 10.3 |
| TC-16 | S4 | Render the cart view with no line | no "Checkout" link | 10.3 |

- **S4** (small): components in `frontend/components/` rendered in jsdom with Testing Library. Catches: page text and disabled buttons. Misses: the Next.js rewrite and the 404 status of `notFound()`.

## Test setup

Backend tests go in `backend/tests/` and run with `pytest`. Frontend tests go in `frontend/tests/` and run with `npx vitest run`.

**Shared setup:**

- Backend: `conftest.py` sets `DATABASE_URL` to `shop_test`, runs `alembic upgrade head` once, and truncates all tables before each test
- Backend fixture catalog: the table below, in each S1 case that does not name empty tables
- Session A and session B are two `TestClient` objects, each with its own cookie jar
- Address Ada: "Ada Lovelace", "1 Main St", "Springfield", "12345", "US"
- Frontend: `tests/fixtures.ts` holds the same three products and address Ada
- E2E `globalSetup`: migrate `shop_test`, truncate it with `RESTART IDENTITY`, run `python -m app.seed`
- E2E `webServer`: uvicorn on `shop_test` and `npm run dev`, with `docker compose up -d` before the run

| ID | Product | Category | Price | Stock |
|----|---------|----------|-------|-------|
| 1 | Coffee Mug | Kitchen | 12.50 | 5 |
| 2 | Tea Pot | Kitchen | 22.49 | 2 |
| 3 | Water Jug | Kitchen | 9.00 | 0 |

## Design: Frontend Components

Each page fetches data and passes it to one component in `frontend/components/`.

| Route | Kind | Component and props | Text |
|-------|------|---------------------|------|
| `/?q=` | Server | `ProductList({ products })`, `SearchForm` (GET form, field `q`) | Name, category, price, "Out of stock", "No products found" |
| `/products/[id]` | Server | `ProductDetail({ product })` | All fields, "In stock: 5" or "Out of stock" |
| `/products/[id]` | Client | `AddToCartButton({ productId, stock })` | "Add to cart", disabled at stock 0. "Added to cart" or backend detail |
| `/products/[id]` | `not-found.tsx` | `notFound()` when `getProduct` gives null | "Product not found" |
| `/cart` | Client | `CartView({ cart, onQuantity, onRemove })` | Lines, "Total: $57.48", "Checkout" link, "Your cart is empty" |
| `/checkout` | Client | `CheckoutForm({ onSubmit })`, `OrderConfirmation({ order })` | "Required", "Order #7 confirmed. Total: $25.00" |
| `/orders` | Client | `OrderList({ orders })` | "Order #7", UTC date, "Coffee Mug × 2", total, "No orders yet" |

The checkout page shows the backend `detail` of a 409 or 422 above the form.

## Design: Frontend Logic (`frontend/lib/`)

The money and cart functions use integer cents. Each money value from the backend is a string.

```ts
// lib/money.ts
export function toCents(amount: string): number {              // "44.98" -> 4498
  const [whole, frac = ""] = amount.split(".");
  return Number(whole) * 100 + Number(frac.padEnd(2, "0"));
}
export function formatUsd(cents: number): string {             // 4498 -> "$44.98"
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(cents / 100);
}
// lib/cart.ts
export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
export const cartTotal = (lines: CartLine[]) => lines.reduce((sum, l) => sum + lineSubtotal(l), 0);
// lib/address.ts: each field that is empty after trim gets "Required"
export function addressErrors(a: ShippingAddress): Partial<Record<keyof ShippingAddress, "Required">>
// lib/api.ts: base URL is BACKEND_URL on the server, "/api" in the browser
export async function api<T>(path: string, init?: RequestInit): Promise<T>   // throws ApiError(status, detail)
export async function getProduct(id: string): Promise<Product | null>        // null on 404 or 422
```

`lib/types.ts` has `Product`, `CartLine`, `Cart`, `ShippingAddress`, `Order`, with the snake_case keys of the schemas.

## Full test commands

None yet. The last task runs the suites that the tasks create.

`spec.py` runs `docker compose up -d --wait db` before each verify command. Do not run it in the verify command.

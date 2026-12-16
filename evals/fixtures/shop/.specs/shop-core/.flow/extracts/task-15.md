# Task 15: Total the cart in cents

Spec: .specs/shop-core
Kind: behavior

_Requirements: 10.1, 10.2, 11.3_
- 15.1 Write failing tests and the shared fixtures (TC-2, TC-3, TC-4)
- 15.2 Add `lineSubtotal` and `cartTotal` to `lib/cart.ts`
**Acceptance:** 0.10 plus 0.20 shows as "$0.30".
- _Design: Frontend Logic; TC-2; TC-3; TC-4; P1_
- _Files: frontend/tests/fixtures.ts, frontend/tests/cart.test.ts, frontend/lib/cart.ts_
- _Verify: `cd frontend && npx vitest run tests/cart.test.ts`_

This run leaves out the optional step 15.3. The user chooses it after the required tasks.

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 15`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 15`

## Criteria

- 10.1 WHEN the shopper opens the cart page, THE frontend SHALL show each line with name, unit price, quantity and line subtotal.
- 10.2 WHEN the shopper opens the cart page, THE frontend SHALL show the cart total.
- 11.3 WHEN the frontend adds 0.10 and 0.20, THE price logic SHALL show "$0.30".

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-2 | S3 | Cart total of two lines, 0.10 × 1 and 0.20 × 1 | "$0.30" | 11.3 |
| TC-3 | S3 | Line subtotal of Tea Pot × 2 | "$44.98" | 10.1 |
| TC-4 | S3 | Cart total of Coffee Mug × 1 and Tea Pot × 2 | "$57.48" | 10.2 |

- **S3** (small): the functions in `frontend/lib/`. Catches: cents, totals, format, address checks. Misses: rendering.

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

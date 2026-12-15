# Implementation Plan: shop-core

## Overview

Two setup tasks make the backend and the frontend projects, and a third makes the tables. Then the backend slices follow the API, from the catalog to the orders, and the frontend slices run beside them, from the money logic to the pages.

## Tasks

### 1. Scaffold the backend and Postgres

- [ ] 1.1 Add `docker-compose.yml`: service `db`, `postgres:17.4`, a `pg_isready` healthcheck
- [ ] 1.2 Add `db/init/create-test-db.sql` that creates `shop_test`
- [ ] 1.3 Add `requirements.txt` with the pinned backend versions
- [ ] 1.4 Create `backend/.venv` with Python 3.12 and install the requirements
- [ ] 1.5 Add `pytest.ini` with `pythonpath = .`
- [ ] 1.6 Add Alembic config that reads `DATABASE_URL`, with offline mode
- [ ] 1.7 Add `db.py`: engine, `Base`, `get_db`, default URL `postgresql+psycopg://shop:shop@localhost:5432/shop`
- [ ] 1.8 Add `main.py` with an empty FastAPI app
- [ ] 1.9 Ignore `.venv`, `__pycache__` and `.pytest_cache`

**Acceptance:** the compose file is valid and `app.main` imports.

### 2. Scaffold the frontend

- [ ] 2.1 Add `package.json` with exact versions, and run `npm install`
- [ ] 2.2 Pin fast-check 4.1.1 and @playwright/test 1.52.0 as dev dependencies
- [ ] 2.3 Add `next.config.ts` with the `/api/*` rewrite to `BACKEND_URL`
- [ ] 2.4 Add Tailwind and shadcn: Button, Input, Card
- [ ] 2.5 Add `vitest.config.ts`: jsdom, React plugin, `globals: true`, exclude `e2e/`
- [ ] 2.6 Add the root layout that loads `globals.css`
- [ ] 2.7 Add `lib/types.ts` with the snake_case keys of the schemas
- [ ] 2.8 Ignore `node_modules`, `.next` and `next-env.d.ts`

**Acceptance:** the TypeScript check passes and Vitest starts.

### 3. Store the shop tables in Postgres

- [ ] 3.1 Add the six models to `models.py`
- [ ] 3.2 Add one migration for each table, `0001_categories` to `0006_order_lines`
- [ ] 3.3 Add the `CHECK` constraints on price, stock and quantity

**Acceptance:** the migrations chain from `0001` to `0006` and give the SQL of each table.

### 4. Search products by name

_Requirements: 2.1, 2.2, 2.3, 2.4_

- [ ] 4.1 Write failing tests and `conftest.py` with the shared setup (TC-23, TC-24, TC-25, TC-26, TC-71)
- [ ] 4.2 Add `ProductOut` and the `Money` serializer
- [ ] 4.3 Add `GET /products?q=`, ordered by `id`
- [ ] 4.4 Match with `ILIKE`, with `%`, `_` and `\` escaped

**Acceptance:** a search for "MUG" gives Coffee Mug, and "%" gives no product.

### 5. Show one product by ID

_Requirements: 3.1, 3.2, 11.1_

- [ ] 5.1 Write failing tests (TC-27, TC-28, TC-29)
- [ ] 5.2 Add `GET /products/{id}`
- [ ] 5.3 Refuse an unknown ID with 404 "product not found: {id}"

**Acceptance:** product 1 has price "12.50", and product 9999 gives 404.

### 6. Seed the catalog

_Requirements: 1.2, 17.1, 17.2, 17.3_

- [ ] 6.1 Write failing tests (TC-54, TC-55, TC-56, TC-58)
- [ ] 6.2 Add `seed(db)` with 4 categories and 20 products
- [ ] 6.3 Insert with `ON CONFLICT (name) DO NOTHING`
- [ ] 6.4 Run `seed` from `python -m app.seed` on `DATABASE_URL`

**Acceptance:** two seed runs leave 20 products in 4 categories.

### 7. Start a guest session

_Requirements: 5.1, 5.3_

- [ ] 7.1 Write failing tests (TC-30, TC-31, TC-32, TC-33)
- [ ] 7.2 Add the dependency `guest_session`
- [ ] 7.3 Add `CartOut`, `CartLineOut` and `GET /cart`

**Acceptance:** a cart request with no known cookie gets a new HttpOnly `session_id` and an empty cart.

### 8. Put a product in the cart

_Requirements: 5.2, 5.4, 6.1, 6.2, 6.3, 8.1, 8.2_

- [ ] 8.1 Write failing tests (TC-34, TC-35, TC-36, TC-37, TC-38, TC-45, TC-46, TC-59, TC-60)
- [ ] 8.2 Add `AddLine` and `POST /cart/lines`
- [ ] 8.3 Raise the quantity of an existing line by 1
- [ ] 8.4 Refuse an unknown product with 404
- [ ] 8.5 Refuse a new quantity above stock with 409, cart unchanged

**Acceptance:** a third add of Tea Pot gives 409 and keeps quantity 2.

### 9. Change the quantity of a line

_Requirements: 7.1, 7.2, 8.3_

- [ ] 9.1 Write failing tests (TC-39, TC-40, TC-41, TC-42, TC-43, TC-44, TC-72)
- [ ] 9.2 Add `SetQuantity` and `PATCH /cart/lines/{product_id}`
- [ ] 9.3 Refuse a quantity above stock with 409, old quantity kept

**Acceptance:** quantity 5 of Coffee Mug is accepted, and 0, 2.5 and 6 are refused.

### 10. Remove a line from the cart

_Requirements: 9.1, 9.2_

- [ ] 10.1 Write failing tests (TC-47, TC-48)
- [ ] 10.2 Add `DELETE /cart/lines/{product_id}`
- [ ] 10.3 Refuse a line that is not in the cart with 404

**Acceptance:** a removed line is no longer in the cart.

### 11. Place an order from the cart

_Requirements: 12.1, 12.2, 12.3, 13.1, 14.1, 14.2, 14.3, 15.1_

- [ ] 11.1 Write failing tests (TC-49, TC-50, TC-51, TC-52, TC-53, TC-63, TC-64, TC-65, TC-66, TC-67, TC-68, TC-69, TC-70, TC-73, TC-74)
- [ ] 11.2 Add `charge(amount)` that returns `True`
- [ ] 11.3 Add `ShippingAddress`, `OrderOut` and `POST /checkout`
- [ ] 11.4 Lock the guest session row first
- [ ] 11.5 Refuse an empty cart with 409 "cart is empty"
- [ ] 11.6 Lower stock with the conditional update, in `product_id` order
- [ ] 11.7 Roll back and refuse with 409 when the update changes no row
- [ ] 11.8 Record the order and its lines, then empty the cart

**Acceptance:** a refused checkout leaves cart, stock and orders unchanged, and stock never goes below 0.

### 12. List the orders of the session

_Requirements: 5.4, 16.1_

- [ ] 12.1 Write failing tests (TC-61, TC-62)
- [ ] 12.2 Add `GET /orders`, newest first by `created_at` then `id`

**Acceptance:** each session sees only its own orders, newest first.

### 13. Document how to run the shop

_Requirements: 18.1_

- [ ] 13.1 Write failing tests (TC-57)
- [ ] 13.2 Write `README.md`: Postgres, migrate, seed, backend, frontend, tests

**Acceptance:** the README gives the seven commands in the order of TC-57.

### 14. Show money in US dollars

_Requirements: 11.2_

- [ ] 14.1 Write failing tests (TC-1)
- [ ] 14.2 Add `toCents` and `formatUsd` to `lib/money.ts`
- [ ] 14.3* Write property tests (P2)

**Acceptance:** "44.98" shows as "$44.98".

### 15. Total the cart in cents

_Requirements: 10.1, 10.2, 11.3_

- [ ] 15.1 Write failing tests and the shared fixtures (TC-2, TC-3, TC-4)
- [ ] 15.2 Add `lineSubtotal` and `cartTotal` to `lib/cart.ts`
- [ ] 15.3* Write property tests (P1)

**Acceptance:** 0.10 plus 0.20 shows as "$0.30".

### 16. Show products on the catalog page

_Requirements: 1.1, 2.4, 4.1_

- [ ] 16.1 Write failing tests (TC-6, TC-7, TC-8)
- [ ] 16.2 Add `ProductList` and `SearchForm`
- [ ] 16.3 Add `api` and `ApiError` to `lib/api.ts`
- [ ] 16.4 Add the catalog page at `/?q=` as a server component

**Acceptance:** the list shows name, category and price, and "Out of stock" at stock 0.

### 17. Show a product page

_Requirements: 3.1, 3.2, 4.1_

- [ ] 17.1 Write failing tests (TC-9, TC-10, TC-12)
- [ ] 17.2 Add `ProductDetail`
- [ ] 17.3 Add `getProduct`: null on 404 or 422
- [ ] 17.4 Add the page `/products/[id]` and its `not-found.tsx`

**Acceptance:** an unknown product ID shows "Product not found".

### 18. Block Add to cart for out-of-stock products

_Requirements: 4.2_

- [ ] 18.1 Write failing tests (TC-11, TC-75)
- [ ] 18.2 Add `AddToCartButton`: disabled at stock 0
- [ ] 18.3 Show "Added to cart" or the backend detail
- [ ] 18.4 Put the button on the product page

**Acceptance:** the button is disabled for Water Jug and enabled for Coffee Mug.

### 19. Show the cart with its total

_Requirements: 10.1, 10.2, 10.3_

- [ ] 19.1 Write failing tests (TC-13, TC-14, TC-15, TC-16)
- [ ] 19.2 Add `CartView` with `onQuantity` and `onRemove`
- [ ] 19.3 Add the client page `/cart`

**Acceptance:** the cart shows "Total: $57.48", or "Your cart is empty" with no checkout link.

### 20. Mark empty address fields as required

_Requirements: 13.2_

- [ ] 20.1 Write failing tests (TC-5, TC-17, TC-18)
- [ ] 20.2 Add `addressErrors` to `lib/address.ts`
- [ ] 20.3 Add `CheckoutForm`: "Required" below each empty field, no submit

**Acceptance:** an empty street shows "Required" and the form does not submit.

### 21. Confirm a placed order

_Requirements: 12.4_

- [ ] 21.1 Write failing tests (TC-19)
- [ ] 21.2 Add `OrderConfirmation`
- [ ] 21.3 Add the client page `/checkout`
- [ ] 21.4 Show the backend detail of a 409 or 422 above the form

**Acceptance:** a placed order shows its order ID and its order total in USD.

### 22. Show the order history page

_Requirements: 16.1, 16.2, 16.3_

- [ ] 22.1 Write failing tests (TC-20, TC-21, TC-22)
- [ ] 22.2 Add `OrderList` with the UTC date
- [ ] 22.3 Add the client page `/orders`

**Acceptance:** the page lists orders newest first, or shows "No orders yet".

### 23. Check the critical flow end to end

_Requirements: 1.1, 2.1, 6.1, 10.2, 12.4, 16.2_

- [ ] 23.1* Write the Playwright suite and its config (TC-76, TC-77, TC-78, TC-79, TC-80)

**Acceptance:** a shopper can search, add, check out and see the order in Chromium.

### 24. Verify the full suite

- [ ] 24.1 Run both test suites
- [ ] 24.2 Check the safety fact (TC-66, TC-69)

**Acceptance:** all backend and frontend tests pass.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "2"] },
    { "id": 1, "tasks": ["3", "14"] },
    { "id": 2, "tasks": ["4", "15"] },
    { "id": 3, "tasks": ["5", "6", "7", "16", "20"] },
    { "id": 4, "tasks": ["8", "17", "19", "21", "22"] },
    { "id": 5, "tasks": ["9", "18"] },
    { "id": 6, "tasks": ["10", "11"] },
    { "id": 7, "tasks": ["12", "13"] },
    { "id": 8, "tasks": ["23"] },
    { "id": 9, "tasks": ["24"] }
  ],
  "details": {
    "1": {
      "kind": "setup",
      "design": ["Systems Touched", "Pinned Versions"],
      "files": ["docker-compose.yml", "db/init/create-test-db.sql", "backend/.gitignore", "backend/requirements.txt", "backend/pytest.ini", "backend/alembic.ini", "backend/alembic/env.py", "backend/alembic/script.py.mako", "backend/app/__init__.py", "backend/app/db.py", "backend/app/main.py"],
      "verify": "docker compose config -q && cd backend && .venv/bin/python -c 'import app.main'"
    },
    "2": {
      "kind": "setup",
      "design": ["Systems Touched", "Pinned Versions", "Shape A"],
      "files": ["frontend/.gitignore", "frontend/package.json", "frontend/package-lock.json", "frontend/tsconfig.json", "frontend/next.config.ts", "frontend/postcss.config.mjs", "frontend/vitest.config.ts", "frontend/components.json", "frontend/app/layout.tsx", "frontend/app/globals.css", "frontend/lib/utils.ts", "frontend/lib/types.ts", "frontend/components/ui/button.tsx", "frontend/components/ui/input.tsx", "frontend/components/ui/card.tsx"],
      "verify": "cd frontend && npx tsc --noEmit && npx vitest run --passWithNoTests"
    },
    "3": {
      "kind": "setup",
      "design": ["Data Models"],
      "files": ["backend/app/models.py", "backend/alembic/versions/0001_categories.py", "backend/alembic/versions/0002_products.py", "backend/alembic/versions/0003_guest_sessions.py", "backend/alembic/versions/0004_cart_lines.py", "backend/alembic/versions/0005_orders.py", "backend/alembic/versions/0006_order_lines.py"],
      "depends_on": ["1"],
      "verify": "cd backend && .venv/bin/python -c 'import app.models' && .venv/bin/alembic upgrade head --sql > /dev/null"
    },
    "4": {
      "design": ["HTTP API", "Schemas", "Key Decisions", "Error Handling"],
      "files": ["backend/tests/conftest.py", "backend/tests/test_catalog.py", "backend/app/schemas.py", "backend/app/catalog.py", "backend/app/main.py"],
      "depends_on": ["3"],
      "verify": "cd backend && .venv/bin/pytest tests/test_catalog.py"
    },
    "5": {
      "design": ["HTTP API", "Schemas", "Error Handling"],
      "files": ["backend/tests/test_product.py", "backend/app/catalog.py"],
      "depends_on": ["4"],
      "verify": "cd backend && .venv/bin/pytest tests/test_product.py"
    },
    "6": {
      "design": ["seed(db: Session) -> None", "Data Models"],
      "files": ["backend/tests/test_seed.py", "backend/app/seed.py"],
      "depends_on": ["4"],
      "verify": "cd backend && .venv/bin/pytest tests/test_seed.py"
    },
    "7": {
      "design": ["guest_session", "HTTP API", "Schemas", "Key Decisions"],
      "files": ["backend/tests/test_session.py", "backend/app/session.py", "backend/app/cart.py", "backend/app/schemas.py", "backend/app/main.py"],
      "depends_on": ["4"],
      "verify": "cd backend && .venv/bin/pytest tests/test_session.py"
    },
    "8": {
      "design": ["Cart Routes", "HTTP API", "Schemas", "Error Handling"],
      "files": ["backend/tests/test_cart_add.py", "backend/app/cart.py", "backend/app/schemas.py"],
      "depends_on": ["7"],
      "verify": "cd backend && .venv/bin/pytest tests/test_cart_add.py"
    },
    "9": {
      "design": ["Cart Routes", "HTTP API", "Schemas", "Error Handling"],
      "files": ["backend/tests/test_cart_quantity.py", "backend/app/cart.py", "backend/app/schemas.py"],
      "depends_on": ["8"],
      "verify": "cd backend && .venv/bin/pytest tests/test_cart_quantity.py"
    },
    "10": {
      "design": ["Cart Routes", "Error Handling"],
      "files": ["backend/tests/test_cart_remove.py", "backend/app/cart.py"],
      "depends_on": ["9"],
      "verify": "cd backend && .venv/bin/pytest tests/test_cart_remove.py"
    },
    "11": {
      "design": ["Placing an Order", "charge", "HTTP API", "Schemas", "Error Handling", "Key Decisions"],
      "files": ["backend/tests/test_checkout.py", "backend/app/payment.py", "backend/app/checkout.py", "backend/app/schemas.py", "backend/app/main.py"],
      "depends_on": ["9"],
      "verify": "cd backend && .venv/bin/pytest tests/test_checkout.py"
    },
    "12": {
      "design": ["HTTP API", "Schemas"],
      "files": ["backend/tests/test_orders.py", "backend/app/orders.py", "backend/app/main.py"],
      "depends_on": ["11"],
      "verify": "cd backend && .venv/bin/pytest tests/test_orders.py"
    },
    "13": {
      "design": ["Systems Touched"],
      "files": ["backend/tests/test_readme.py", "README.md"],
      "depends_on": ["6"],
      "verify": "cd backend && .venv/bin/pytest tests/test_readme.py"
    },
    "14": {
      "design": ["Frontend Logic"],
      "files": ["frontend/tests/money.test.ts", "frontend/lib/money.ts"],
      "depends_on": ["2"],
      "verify": "cd frontend && npx vitest run tests/money.test.ts"
    },
    "15": {
      "design": ["Frontend Logic"],
      "files": ["frontend/tests/fixtures.ts", "frontend/tests/cart.test.ts", "frontend/lib/cart.ts"],
      "depends_on": ["14"],
      "verify": "cd frontend && npx vitest run tests/cart.test.ts"
    },
    "16": {
      "design": ["Frontend Components", "Frontend Logic", "Shape A"],
      "files": ["frontend/tests/product-list.test.tsx", "frontend/components/ProductList.tsx", "frontend/components/SearchForm.tsx", "frontend/lib/api.ts", "frontend/app/page.tsx"],
      "depends_on": ["15"],
      "verify": "cd frontend && npx vitest run tests/product-list.test.tsx"
    },
    "17": {
      "design": ["Frontend Components", "Frontend Logic"],
      "files": ["frontend/tests/product-detail.test.tsx", "frontend/components/ProductDetail.tsx", "frontend/lib/api.ts", "frontend/app/products/[id]/page.tsx", "frontend/app/products/[id]/not-found.tsx"],
      "depends_on": ["16"],
      "verify": "cd frontend && npx vitest run tests/product-detail.test.tsx"
    },
    "18": {
      "design": ["Frontend Components", "Frontend Logic"],
      "files": ["frontend/tests/add-to-cart-button.test.tsx", "frontend/components/AddToCartButton.tsx", "frontend/app/products/[id]/page.tsx"],
      "depends_on": ["17"],
      "verify": "cd frontend && npx vitest run tests/add-to-cart-button.test.tsx"
    },
    "19": {
      "design": ["Frontend Components", "Frontend Logic"],
      "files": ["frontend/tests/cart-view.test.tsx", "frontend/components/CartView.tsx", "frontend/app/cart/page.tsx"],
      "depends_on": ["15", "16"],
      "verify": "cd frontend && npx vitest run tests/cart-view.test.tsx"
    },
    "20": {
      "design": ["Frontend Logic", "Frontend Components"],
      "files": ["frontend/tests/address.test.ts", "frontend/tests/checkout-form.test.tsx", "frontend/lib/address.ts", "frontend/components/CheckoutForm.tsx"],
      "depends_on": ["15"],
      "verify": "cd frontend && npx vitest run tests/address.test.ts tests/checkout-form.test.tsx"
    },
    "21": {
      "design": ["Frontend Components", "Frontend Logic"],
      "files": ["frontend/tests/order-confirmation.test.tsx", "frontend/components/OrderConfirmation.tsx", "frontend/app/checkout/page.tsx"],
      "depends_on": ["16", "20"],
      "verify": "cd frontend && npx vitest run tests/order-confirmation.test.tsx"
    },
    "22": {
      "design": ["Frontend Components", "Frontend Logic"],
      "files": ["frontend/tests/order-list.test.tsx", "frontend/components/OrderList.tsx", "frontend/app/orders/page.tsx"],
      "depends_on": ["16"],
      "verify": "cd frontend && npx vitest run tests/order-list.test.tsx"
    },
    "23": {
      "kind": "e2e",
      "design": ["Architecture", "Frontend Components"],
      "files": ["frontend/playwright.config.ts", "frontend/e2e/global-setup.ts", "frontend/e2e/shop.spec.ts"],
      "depends_on": ["5", "6", "10", "12", "13", "18", "19", "21", "22"],
      "verify": "cd frontend && npx playwright test"
    },
    "24": {
      "kind": "final",
      "design": ["Blast Radius"],
      "depends_on": ["23"],
      "verify": "cd backend && .venv/bin/pytest && cd ../frontend && npx vitest run"
    }
  }
}
```

## Notes

- Verify commands run with no active virtual environment, so they call `backend/.venv/bin/pytest`.
- Backend tests need Postgres. After wave 0, set the START command to `docker compose up -d --wait`.
- A setup task writes only its declared files. Delete each extra file that a generator writes.
- A property test goes in the test file that its task declares.

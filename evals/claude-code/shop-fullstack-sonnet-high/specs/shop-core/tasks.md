# Implementation Plan: shop-core

## Overview

Wave 0 starts the backend and the frontend toolchains in two parallel slices. Each later slice adds one behavior of the catalog, the cart, checkout or orders, and the README and the full run come last.

## Tasks

### 1. Take the fake payment

_Requirements: 12.1_

- [ ] 1.1 Write a failing test for the payment result (TC-4)
- [ ] 1.2 Add `pyproject.toml`: `requires-python = "~=3.13.0"`, `==` pins, a `test` extra
- [ ] 1.3 Pin FastAPI, Uvicorn, SQLAlchemy, psycopg, Alembic and Pydantic
- [ ] 1.4 Pin pytest, HTTPX and Hypothesis in the `test` extra
- [ ] 1.5 Add `.python-version` with `3.13`
- [ ] 1.6 Add `app/__init__.py` and `pay(total)` that returns `PaymentResult(success=True)`

**Acceptance:** `pay(Decimal("44.98"))` returns a success result and calls no external service.

### 2. Seed the catalog

_Requirements: 1.1, 1.2, 1.3, 1.4_

- [ ] 2.1 Write failing tests for the seed counts, fields and second run (TC-1, TC-2, TC-3, TC-50)
- [ ] 2.2 Add `docker-compose.yml`: one `db` service, `postgres:17`, user `shop`, `pg_isready` healthcheck
- [ ] 2.3 Add `db/init/01-test-db.sql` that creates `shop_test`
- [ ] 2.4 Add `db.py`: the engine from `DATABASE_URL` and the `get_db` dependency
- [ ] 2.5 Add Alembic: `alembic.ini` and an `env.py` that reads `DATABASE_URL`
- [ ] 2.6 Add revisions 0001 `categories` and 0002 `products`; CHECK `price > 0`, `stock >= 0`
- [ ] 2.7 Add the `Category` and `Product` models
- [ ] 2.8 Add `seed(db)` with the 4 Categories and 20 Products of `CATALOG`
- [ ] 2.9 Make a second run insert no row: `ON CONFLICT (name) DO NOTHING`
- [ ] 2.10 Run `seed` from `python -m app.seed`
- [ ] 2.11 Add `conftest.py`: migrate `shop_test` once, truncate before each `db` test

**Acceptance:** a second seed run leaves 20 Products in 4 Categories.

### 3. List the products by name

_Requirements: 2.1, 2.2_

- [ ] 3.1 Write failing tests for the order and the fields of the list (TC-15, TC-16)
- [ ] 3.2 Add the Pydantic schemas of Data Models, with `Money` as a 2-place string
- [ ] 3.3 Add `GET /api/products`, ordered by name, with the Category name
- [ ] 3.4 Add `main.py` that mounts the catalog router below `/api`
- [ ] 3.5 Add fixtures: Kitchen catalog, Address, Clients A and B, Standard Cart
- [ ] 3.6 Point the `get_db` dependency of the app at `shop_test` in the tests

**Acceptance:** the list returns the 3 Kitchen Products ordered by name, with the price "19.99" as a string.

### 4. Search products by name

_Requirements: 3.1, 3.2, 3.3, 3.4_

- [ ] 4.1 Write failing tests for the search results (TC-17, TC-18, TC-19, TC-20)
- [ ] 4.2 Add `q` to `GET /api/products`: `Product.name.icontains(q, autoescape=True)`
- [ ] 4.3 Keep all Products when `q` is empty
- [ ] 4.4* Write property tests (P3)

**Acceptance:** a search for "MUG" returns "Coffee Mug", and a search for "xyz" returns an empty list.

### 5. Get one product by its ID

_Requirements: 4.2_

- [ ] 5.1 Write a failing test for an unknown product ID (TC-21)
- [ ] 5.2 Add `GET /api/products/{id}` that returns `ProductOut`
- [ ] 5.3 Return 404 `"product not found: {id}"` when the ID does not exist

**Acceptance:** `GET /api/products/999` returns 404 with "product not found: 999".

### 6. Show product cards on the home page

_Requirements: 2.3_

- [ ] 6.1 Write a failing test for the card of Product 1 (TC-5)
- [ ] 6.2 Add `.gitignore`: `.venv`, Python caches, `.hypothesis`, `node_modules`, `.next`, `next-env.d.ts`
- [ ] 6.3 Add `package.json` with exact versions and a `dev` script; keep `package-lock.json`
- [ ] 6.4 Pin each frontend package that later tasks use; Node 24 in `.nvmrc`
- [ ] 6.5 Add `tsconfig.json` and `next.config.ts` with the `/api/*` rewrite to `API_URL`
- [ ] 6.6 Add Tailwind CSS: `postcss.config.mjs` and `app/globals.css`
- [ ] 6.7 Add shadcn/ui: `components.json`, `lib/utils.ts` and the `Card` component
- [ ] 6.8 Add `app/layout.tsx` with links to the home page, Cart and Orders
- [ ] 6.9 Add `lib/api.ts`: the types, `ApiError` and each client function
- [ ] 6.10 Add `formatPrice` and `productCard`
- [ ] 6.11 Add `app/page.tsx`: a search form for `?q=` and a card for each Product

**Acceptance:** the card of Product 1 shows "Coffee Mug", "$19.99" and a link to "/products/1".

### 7. Show a product page

_Requirements: 4.1, 7.3_

- [ ] 7.1 Write failing tests for the page view and the stock state (TC-6, TC-9)
- [ ] 7.2 Add `stockState`: "Out of stock" for Stock 0, else "N in stock"
- [ ] 7.3 Add `productPage` with name, Category, price, stock label and `canAdd`
- [ ] 7.4 Add the shadcn/ui `Button` component
- [ ] 7.5 Add `app/products/[id]/page.tsx` that renders `productPage`
- [ ] 7.6 Add `AddToCartButton`: it calls `addToCart` and is off when `canAdd` is false

**Acceptance:** Product 1 shows "5 in stock", and a Product with Stock 0 shows "Out of stock" with the button off.

### 8. Show "Product not found" for an unknown ID

_Requirements: 4.3_

- [ ] 8.1 Write failing tests for the 404 product and its page view (TC-7, TC-8)
- [ ] 8.2 Return `null` from `getProduct` on HTTP 404
- [ ] 8.3 Return the message "Product not found" from `productPage(null)`
- [ ] 8.4 Render the message on `app/products/[id]/page.tsx`

**Acceptance:** an unknown product ID shows "Product not found" in place of the Product.

### 9. Start a guest session on a cart request

_Requirements: 5.1, 5.2, 5.3_

- [ ] 9.1 Write failing tests for a new, a known and an unknown cookie (TC-22, TC-23, TC-24, TC-52)
- [ ] 9.2 Add revisions 0003 `guest_sessions` and 0004 `cart_lines`, with CHECK `quantity >= 1`
- [ ] 9.3 Add the `GuestSession` and `CartLine` models
- [ ] 9.4 Add the `guest_session` dependency with the `shop_session` cookie
- [ ] 9.5 Add `build_cart` and `GET /api/cart`
- [ ] 9.6 Mount the cart router in `main.py`

**Acceptance:** the first cart request sets an HttpOnly `shop_session` cookie, and a request with that cookie sets none.

### 10. Put a product in the cart

_Requirements: 6.1, 6.2, 6.3, 6.4, 10.2, 10.3_

- [ ] 10.1 Write failing tests for add, merge, refusals and totals (TC-26, TC-27, TC-28, TC-29, TC-37, TC-38)
- [ ] 10.2 Add `POST /api/cart/lines` that stores the Cart Line
- [ ] 10.3 Add N to the quantity of a line that exists
- [ ] 10.4 Return 404 `"product not found: {id}"` for an unknown Product
- [ ] 10.5* Write property tests (P1)

**Acceptance:** the Standard Cart has the total "44.98" and each amount as a 2-place string.

### 11. Change the quantity of a cart line

_Requirements: 8.1, 8.2, 8.3_

- [ ] 11.1 Write failing tests for a new quantity and its refusals (TC-32, TC-33, TC-34)
- [ ] 11.2 Add `PUT /api/cart/lines/{product_id}` that stores the new quantity
- [ ] 11.3 Return 404 `"product not in cart: {product_id}"` when no line matches

**Acceptance:** a "Coffee Mug" line set from 2 to 4 has the quantity 4.

### 12. Refuse a cart quantity above stock

_Requirements: 7.1, 7.2_

- [ ] 12.1 Write failing tests for a quantity above and equal to Stock (TC-30, TC-31, TC-51)
- [ ] 12.2 Add `check_stock`: 409 `"not enough stock: {name}"` for a quantity above Stock
- [ ] 12.3 Call `check_stock` in `add_line` with the old plus the new quantity
- [ ] 12.4 Call `check_stock` in `set_quantity` with the new quantity

**Acceptance:** an add of 6 "Coffee Mug" returns 409, and an add of 5 is accepted.

### 13. Remove a product from the cart

_Requirements: 9.1, 9.2_

- [ ] 13.1 Write failing tests for a removal and a missing line (TC-35, TC-36)
- [ ] 13.2 Add `DELETE /api/cart/lines/{product_id}` that deletes the line
- [ ] 13.3 Return 404 `"product not in cart: {product_id}"` when no row matched

**Acceptance:** a removed "Coffee Mug" line is absent from the next cart response.

### 14. Show the cart page

_Requirements: 10.1, 10.4_

- [ ] 14.1 Write failing tests for a full and an empty cart view (TC-10, TC-11)
- [ ] 14.2 Add `cartView`: the lines with formatted amounts, the total and `showCheckout`
- [ ] 14.3 Set "Your cart is empty" and no checkout button for a Cart with no line
- [ ] 14.4 Add the shadcn/ui `Input` component
- [ ] 14.5 Add `app/cart/page.tsx` with quantity inputs, remove buttons and a checkout link

**Acceptance:** an empty Cart shows "Your cart is empty" and no checkout button.

### 15. Check out the cart

_Requirements: 11.1, 11.2, 11.3, 12.2, 13.1, 13.2_

- [ ] 15.1 Write failing tests for the Order, Stock, Cart and address (TC-39, TC-40, TC-41, TC-42, TC-43, TC-44)
- [ ] 15.2 Add revisions 0005 `orders` and 0006 `order_lines`, with CHECK `quantity >= 1`
- [ ] 15.3 Add the `Order` and `OrderLine` models
- [ ] 15.4 Add `POST /api/checkout`: steps 1, 2 and 6 to 12 of Placing an Order
- [ ] 15.5 Mount the checkout router in `main.py`

**Acceptance:** a checkout of the Standard Cart returns 201 with the status "paid" and the total "44.98", and empties the Cart.

### 16. Refuse checkout of an empty cart

_Requirements: 14.1_

- [ ] 16.1 Write a failing test for a checkout with no Cart Line (TC-45)
- [ ] 16.2 Add step 4 of Placing an Order: 400 `"cart is empty"`

**Acceptance:** a checkout of an empty Cart returns 400 "cart is empty" and creates no Order.

### 17. Refuse checkout above stock

_Requirements: 15.1, 15.2, 15.3_

- [ ] 17.1 Write failing tests for the refusal, the rollback and Stock 0 (TC-46, TC-47, TC-53, TC-54)
- [ ] 17.2 Add step 3: lock the cart products with `FOR UPDATE`, ordered by ID
- [ ] 17.3 Add step 5: call `check_stock` for each line
- [ ] 17.4* Write property tests (P2)

**Acceptance:** a refused checkout returns 409 and changes no Order, Stock or Cart row.

### 18. Check out from the address form

_Requirements: 11.4, 13.3_

- [ ] 18.1 Write failing tests for the confirmation and the field errors (TC-12, TC-13)
- [ ] 18.2 Add `ADDRESS_FIELDS` and `fieldErrors`: map each `["body", field]` item to its `msg`
- [ ] 18.3 Add `confirmation` with the Order ID and the formatted total
- [ ] 18.4 Add `app/checkout/page.tsx`: the address form, with each error next to its field
- [ ] 18.5 Show the confirmation after a 201 response

**Acceptance:** a blank city shows its error next to the city field; a paid Order shows its ID and total.

### 19. List the orders of the session

_Requirements: 5.4, 16.1, 16.2_

- [ ] 19.1 Write failing tests for order, fields and session isolation (TC-25, TC-48, TC-49)
- [ ] 19.2 Add `GET /api/orders` with the Orders of the session, newest first
- [ ] 19.3 Give each Order its lines, Shipping Address and total

**Acceptance:** Client A sees its Orders newest first, and Client B sees no Order.

### 20. Show the order history page

_Requirements: 16.3_

- [ ] 20.1 Write a failing test for the orders view with no Order (TC-14)
- [ ] 20.2 Add `ordersView`: each Order with ID, date, status, total and lines
- [ ] 20.3 Set "No orders yet" when the list is empty
- [ ] 20.4 Add `app/orders/page.tsx` that renders `ordersView`

**Acceptance:** a Guest Session with no Order sees "No orders yet".

### 21. Document the local setup

_Requirements: 1.1_

- [ ] 21.1 Write `README.md`: start Postgres with `docker compose up -d db`
- [ ] 21.2 Add the setup: install, `alembic upgrade head`, `python -m app.seed`
- [ ] 21.3 Add the servers: `uvicorn app.main:app` on 8000, `npm run dev` on 3000
- [ ] 21.4 Add the tests: `cd backend && pytest`, `cd frontend && npx vitest run`

**Acceptance:** the README gives each command from the Postgres start to both test runs.

### 22. Verify the full suite

- [ ] 22.1 Run both test suites with Postgres up
- [ ] 22.2 Check that a refused checkout changes no Order, Stock or Cart row (TC-47)

**Acceptance:** all tests pass.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "6"] },
    { "id": 1, "tasks": ["2", "7", "20"] },
    { "id": 2, "tasks": ["3", "8", "14"] },
    { "id": 3, "tasks": ["4", "9", "18"] },
    { "id": 4, "tasks": ["5", "10"] },
    { "id": 5, "tasks": ["11", "15"] },
    { "id": 6, "tasks": ["12", "16"] },
    { "id": 7, "tasks": ["13", "17"] },
    { "id": 8, "tasks": ["19"] },
    { "id": 9, "tasks": ["21"] },
    { "id": 10, "tasks": ["22"] }
  ],
  "details": {
    "1": {
      "design": ["pay(total: Decimal) -> PaymentResult", "Key Decisions", "Systems Touched"],
      "files": ["backend/pyproject.toml", "backend/.python-version", "backend/app/__init__.py", "backend/app/payment.py", "backend/tests/test_payment.py"],
      "verify": "cd backend && pytest tests/test_payment.py"
    },
    "2": {
      "design": ["seed(db: Session) -> None", "Data Models", "Key Decisions", "Systems Touched"],
      "files": ["docker-compose.yml", "db/init/01-test-db.sql", "backend/alembic.ini", "backend/alembic/env.py", "backend/alembic/versions/0001_categories.py", "backend/alembic/versions/0002_products.py", "backend/app/db.py", "backend/app/models.py", "backend/app/seed.py", "backend/tests/conftest.py", "backend/tests/test_seed.py"],
      "depends_on": ["1"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_seed.py"
    },
    "3": {
      "design": ["HTTP Routes", "Data Models", "Systems Touched"],
      "files": ["backend/app/schemas.py", "backend/app/catalog.py", "backend/app/main.py", "backend/tests/conftest.py", "backend/tests/test_catalog.py"],
      "depends_on": ["2"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_catalog.py"
    },
    "4": {
      "design": ["HTTP Routes"],
      "files": ["backend/app/catalog.py", "backend/tests/test_catalog.py"],
      "depends_on": ["3"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_catalog.py"
    },
    "5": {
      "design": ["HTTP Routes", "Error Handling"],
      "files": ["backend/app/catalog.py", "backend/tests/test_catalog.py"],
      "depends_on": ["4"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_catalog.py"
    },
    "6": {
      "design": ["Shop UI Pages", "frontend/lib/ Functions", "Key Decisions", "Systems Touched"],
      "files": [".gitignore", "frontend/package.json", "frontend/package-lock.json", "frontend/.nvmrc", "frontend/tsconfig.json", "frontend/next.config.ts", "frontend/postcss.config.mjs", "frontend/components.json", "frontend/app/globals.css", "frontend/app/layout.tsx", "frontend/app/page.tsx", "frontend/components/ui/card.tsx", "frontend/lib/utils.ts", "frontend/lib/api.ts", "frontend/lib/money.ts", "frontend/lib/catalog.ts", "frontend/lib/catalog.test.ts"],
      "verify": "cd frontend && npx vitest run lib/catalog.test.ts"
    },
    "7": {
      "design": ["Shop UI Pages", "frontend/lib/ Functions"],
      "files": ["frontend/lib/catalog.ts", "frontend/lib/catalog.test.ts", "frontend/components/ui/button.tsx", "frontend/app/products/[id]/page.tsx", "frontend/app/products/[id]/add-to-cart-button.tsx"],
      "depends_on": ["6"],
      "verify": "cd frontend && npx vitest run lib/catalog.test.ts"
    },
    "8": {
      "design": ["Shop UI Pages", "frontend/lib/ Functions"],
      "files": ["frontend/lib/api.ts", "frontend/lib/api.test.ts", "frontend/lib/catalog.ts", "frontend/lib/catalog.test.ts", "frontend/app/products/[id]/page.tsx"],
      "depends_on": ["7"],
      "verify": "cd frontend && npx vitest run lib/api.test.ts lib/catalog.test.ts"
    },
    "9": {
      "design": ["guest_session", "build_cart", "HTTP Routes", "Data Models", "Key Decisions"],
      "files": ["backend/alembic/versions/0003_guest_sessions.py", "backend/alembic/versions/0004_cart_lines.py", "backend/app/models.py", "backend/app/session.py", "backend/app/cart.py", "backend/app/main.py", "backend/tests/test_session.py"],
      "depends_on": ["3"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_session.py"
    },
    "10": {
      "design": ["add_line", "HTTP Routes", "Error Handling"],
      "files": ["backend/app/cart.py", "backend/tests/test_cart.py"],
      "depends_on": ["9"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_cart.py"
    },
    "11": {
      "design": ["set_quantity", "HTTP Routes", "Error Handling"],
      "files": ["backend/app/cart.py", "backend/tests/test_cart.py"],
      "depends_on": ["10"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_cart.py"
    },
    "12": {
      "design": ["check_stock", "add_line", "set_quantity", "Error Handling"],
      "files": ["backend/app/cart.py", "backend/tests/test_cart.py"],
      "depends_on": ["11"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_cart.py"
    },
    "13": {
      "design": ["remove_line", "HTTP Routes", "Error Handling"],
      "files": ["backend/app/cart.py", "backend/tests/test_cart.py"],
      "depends_on": ["12"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_cart.py"
    },
    "14": {
      "design": ["Shop UI Pages", "frontend/lib/ Functions"],
      "files": ["frontend/lib/cart.ts", "frontend/lib/cart.test.ts", "frontend/components/ui/input.tsx", "frontend/app/cart/page.tsx"],
      "depends_on": ["7"],
      "verify": "cd frontend && npx vitest run lib/cart.test.ts"
    },
    "15": {
      "design": ["checkout(address", "Placing an Order", "pay(total: Decimal) -> PaymentResult", "Data Models", "HTTP Routes", "Error Handling"],
      "files": ["backend/alembic/versions/0005_orders.py", "backend/alembic/versions/0006_order_lines.py", "backend/app/models.py", "backend/app/checkout.py", "backend/app/main.py", "backend/tests/test_checkout.py"],
      "depends_on": ["1", "10"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_checkout.py"
    },
    "16": {
      "design": ["Placing an Order", "Error Handling"],
      "files": ["backend/app/checkout.py", "backend/tests/test_checkout.py"],
      "depends_on": ["15"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_checkout.py"
    },
    "17": {
      "design": ["Placing an Order", "check_stock", "Error Handling", "Blast Radius"],
      "files": ["backend/app/checkout.py", "backend/tests/test_checkout.py"],
      "depends_on": ["12", "16"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_checkout.py"
    },
    "18": {
      "design": ["Shop UI Pages", "frontend/lib/ Functions"],
      "files": ["frontend/lib/checkout.ts", "frontend/lib/checkout.test.ts", "frontend/app/checkout/page.tsx"],
      "depends_on": ["14"],
      "verify": "cd frontend && npx vitest run lib/checkout.test.ts"
    },
    "19": {
      "design": ["list_orders", "HTTP Routes", "Data Models"],
      "files": ["backend/app/checkout.py", "backend/tests/test_orders.py"],
      "depends_on": ["17"],
      "verify": "docker compose up -d --wait db && cd backend && pytest tests/test_orders.py"
    },
    "20": {
      "design": ["Shop UI Pages", "frontend/lib/ Functions"],
      "files": ["frontend/lib/orders.ts", "frontend/lib/orders.test.ts", "frontend/app/orders/page.tsx"],
      "depends_on": ["6"],
      "verify": "cd frontend && npx vitest run lib/orders.test.ts"
    },
    "21": {
      "kind": "guard",
      "design": ["Architecture", "Key Decisions", "seed(db: Session) -> None"],
      "files": ["README.md"],
      "depends_on": ["5", "8", "13", "18", "19", "20"],
      "verify": "grep -q 'docker compose up' README.md && grep -q 'alembic upgrade head' README.md && grep -q 'python -m app.seed' README.md && grep -q 'uvicorn app.main:app' README.md && grep -q 'npm run dev' README.md && grep -q 'npx vitest run' README.md"
    },
    "22": {
      "kind": "final",
      "design": ["Blast Radius"],
      "depends_on": ["21"],
      "verify": "docker compose up -d --wait db && cd backend && pytest && cd ../frontend && npx vitest run"
    }
  }
}
```

## Notes

- Run backend commands from `backend/` in a Python 3.13 venv after `pip install -e '.[test]'`.
- Tasks 1 and 6 pin each package. A later task adds no package.
- Property tests P1 to P3 use Hypothesis. Truncate the tables in each example.
- Make only the declared files. `create-next-app` and the shadcn CLI make more, so write their output by hand.
- Each Alembic revision creates one table. Its `down_revision` is the revision before it.
- Files in `frontend/lib/` import with relative paths, so Vitest needs no config file.

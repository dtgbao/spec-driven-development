# Requirements Document

## Introduction

The spec-driven-development plugin needs a small, realistic web shop to explore and extend. The repository is empty today. This spec defines a guest shop: a catalog with search, a cart per guest session, checkout with a fake payment, order history, and seed data.

### Constraints

- Stack: PostgreSQL in docker compose with Alembic; FastAPI, SQLAlchemy, Pydantic, pytest; Next.js App Router with TypeScript, Tailwind CSS, shadcn/ui, Vitest.
- Docker runs only Postgres. No external service.
- Each dependency has a pinned version.
- Each table change has its own Alembic migration.
- The frontend price and cart logic is in `frontend/lib/`. Vitest tests it with no browser.
- Test commands: `cd backend && pytest` and `cd frontend && npx vitest run`.
- The shop has these features and no others.

### Success Criteria

- **Flow:** A shopper searches for a product, puts it in the cart, checks out, and sees the order ID and the total.
- **Flow:** A shopper opens the order history and sees the orders of the session.
- **Typical input:** A cart with 1 to 5 products from the seed data, and an address in the United States.

## Out of Scope

- Stock reservation during checkout.
- Discount codes.
- Admin role and product management.
- Back-in-stock waitlist.
- User accounts and login.
- Pagination and category filters in the catalog.
- Tax and shipping fees.

## Glossary

| Term | Definition |
|------|-----------|
| **Shopper** | A guest who uses the shop with no account. |
| **Guest session** | The state of one shopper, found by the session ID. |
| **Session ID** | A random ID that the backend sends in an HTTP-only cookie. |
| **Product** | An item for sale, with name, description, category, price and stock. |
| **Category** | A named group of products. |
| **Stock** | The count of units of a product that the shop can sell. |
| **Cart** | The products that a guest session will buy, kept in Postgres. |
| **Cart line** | One product in the cart, with its quantity. |
| **Line subtotal** | The unit price of a line times its quantity. |
| **Cart total** | The sum of the line subtotals of the cart. |
| **Order** | A paid purchase of a guest session, with lines, shipping address and order total. |
| **Order total** | The sum of the line subtotals of the order. No tax, no shipping fee. |
| **Fake payment** | A backend function that always reports success. |
| **Shipping address** | Full name, street, city, postal code and country. |
| **Seed command** | The command that loads the catalog data into the database. |

## Requirements

### Requirement 1: List All Products

**User Story:** As a shopper, I want to see all products, so that I can select what to buy.

#### Acceptance Criteria

1. WHEN the shopper opens the catalog page, THE frontend SHALL show each product with its name, category and price.
2. THE catalog page SHALL show all products on one page.

---

### Requirement 2: Search Products by Name

**User Story:** As a shopper, I want to search products by name, so that I find a product without reading the full list.

#### Acceptance Criteria

1. WHEN the shopper searches for a term, THE catalog page SHALL show only the products whose name contains the term, with no regard to case.
2. WHEN the shopper searches for "MUG", THE catalog page SHALL show a product named "Coffee Mug".
3. WHEN the search term is empty, THE catalog page SHALL show all products.
4. IF no product name contains the term, THEN THE catalog page SHALL show "No products found".

---

### Requirement 3: Show a Product Page

**User Story:** As a shopper, I want a page for each product, so that I can read about it before I buy.

#### Acceptance Criteria

1. WHEN the shopper opens a product page, THE frontend SHALL show the name, description, category, price and stock of the product.
2. IF the product ID does not exist, THEN THE product page SHALL show "Product not found" with HTTP status 404.

---

### Requirement 4: Mark Out-of-Stock Products

**User Story:** As a shopper, I want to see which products are out of stock, so that I do not try to buy them.

#### Acceptance Criteria

1. WHILE a product has stock 0, THE catalog page and the product page SHALL show "Out of stock" for it.
2. WHILE a product has stock 0, THE product page SHALL disable its "Add to cart" button.

---

### Requirement 5: Start a Guest Session

**User Story:** As a shopper, I want the shop to remember my cart, so that I can buy with no account.

#### Acceptance Criteria

1. WHEN a cart request has no session cookie, THE backend SHALL set an HTTP-only cookie with a new random session ID of 128 bits or more.
2. WHEN a cart request has a known session ID, THE backend SHALL use the cart of that session.
3. IF a cart request has an unknown session ID, THEN THE backend SHALL set a cookie with a new session ID and an empty cart.
4. THE backend SHALL show to each guest session only its own cart and orders.

---

### Requirement 6: Add a Product to the Cart

**User Story:** As a shopper, I want to add a product to my cart, so that I can buy it later.

#### Acceptance Criteria

1. WHEN the shopper adds a product that is not in the cart, THE cart SHALL hold a new line for it with quantity 1.
2. WHEN the shopper adds a product that is already in the cart, THE backend SHALL raise the quantity of its line by 1.
3. IF the product ID does not exist, THEN THE backend SHALL refuse the request with HTTP status 404.

---

### Requirement 7: Change the Quantity of a Line

**User Story:** As a shopper, I want to change the quantity of a cart line, so that I buy the count that I need.

#### Acceptance Criteria

1. WHEN the shopper sets the quantity of a line to a whole number from 1 to the stock, THE cart SHALL show that quantity.
2. IF the new quantity is less than 1 or not a whole number, THEN THE backend SHALL refuse it with HTTP status 422 and keep the old quantity.

---

### Requirement 8: Refuse a Cart Quantity Above Stock

**User Story:** As a shopper, I want the cart to hold only what the shop has, so that checkout does not fail later.

#### Acceptance Criteria

1. IF the shopper adds a product with stock 0, THEN THE backend SHALL refuse it with HTTP status 409 and leave the cart unchanged.
2. IF an add makes the quantity of a line more than the stock, THEN THE backend SHALL refuse it with HTTP status 409 and keep the old quantity.
3. IF the shopper sets the quantity of a line to more than the stock, THEN THE backend SHALL refuse it with HTTP status 409 and keep the old quantity.

---

### Requirement 9: Remove a Line from the Cart

**User Story:** As a shopper, I want to remove a line from my cart, so that I do not buy that product.

#### Acceptance Criteria

1. WHEN the shopper removes a line, THE cart SHALL no longer show that line.
2. IF the line is not in the cart of the session, THEN THE backend SHALL refuse the request with HTTP status 404.

---

### Requirement 10: Show the Cart and Its Total

**User Story:** As a shopper, I want to see my cart and its total, so that I know what I will pay.

#### Acceptance Criteria

1. WHEN the shopper opens the cart page, THE frontend SHALL show each line with name, unit price, quantity and line subtotal.
2. WHEN the shopper opens the cart page, THE frontend SHALL show the cart total.
3. WHILE the cart is empty, THE cart page SHALL show "Your cart is empty" and no checkout button.

---

### Requirement 11: Show Money in US Dollars

**User Story:** As a shopper, I want exact prices in dollars, so that the totals that I see are correct.

#### Acceptance Criteria

1. THE backend SHALL send each money amount in JSON as a decimal string with two decimals, such as "44.98".
2. THE frontend SHALL show each money amount in USD with two decimals, such as "$44.98".
3. WHEN the frontend adds 0.10 and 0.20, THE price logic SHALL show "$0.30".

---

### Requirement 12: Check Out the Cart

**User Story:** As a shopper, I want to pay for my cart and give a shipping address, so that I get my products.

#### Acceptance Criteria

1. WHEN the shopper submits a complete shipping address with a cart that is not empty, THE backend SHALL record a paid order with the cart lines, the address and the order total.
2. WHEN the backend records the order, THE backend SHALL lower the stock of each product by the quantity of its line.
3. WHEN the backend records the order, THE cart of the session SHALL be empty.
4. WHEN the backend records the order, THE frontend SHALL show a confirmation with the order ID and the order total.

---

### Requirement 13: Refuse an Incomplete Shipping Address

**User Story:** As a shopper, I want to know which address field is missing, so that my order reaches me.

#### Acceptance Criteria

1. IF a shipping address field is empty or holds only spaces, THEN THE backend SHALL refuse the checkout with HTTP status 422 and name the field.
2. IF a shipping address field is empty, THEN THE checkout form SHALL show "Required" below that field and not submit.

---

### Requirement 14: Refuse Checkout Above Stock

**User Story:** As a shopper, I want checkout to stop when the shop lacks units, so that I do not pay for products that I cannot get.

#### Acceptance Criteria

1. IF the quantity of a cart line is more than the stock at checkout, THEN THE backend SHALL refuse the checkout with HTTP status 409 and name the product.
2. IF the backend refuses a checkout, THEN THE backend SHALL keep the cart, the stock and the order history unchanged.
3. THE backend SHALL keep the stock of each product at 0 or more, also when two checkouts run at the same time.

---

### Requirement 15: Refuse Checkout of an Empty Cart

**User Story:** As a shopper, I want a second submit to make no second order, so that I do not pay twice.

#### Acceptance Criteria

1. IF the cart is empty at checkout, THEN THE backend SHALL refuse the checkout with HTTP status 409 and record no order.

---

### Requirement 16: Show Order History

**User Story:** As a shopper, I want to see my past orders, so that I can check what I bought.

#### Acceptance Criteria

1. WHEN the shopper opens the order history page, THE frontend SHALL list the orders of the session, newest first.
2. WHEN the frontend lists an order, THE order history page SHALL show its order ID, date, lines and order total.
3. WHILE the session has no orders, THE order history page SHALL show "No orders yet".

---

### Requirement 17: Seed the Catalog

**User Story:** As a reviewer of the specs, I want seed data, so that the shop has products to show and test.

#### Acceptance Criteria

1. WHEN the seed command runs on an empty database, THE database SHALL hold 20 products in 4 categories.
2. THE seed command SHALL give each product a name, a description, a price more than 0.00 and a stock of 0 or more.
3. WHEN the seed command runs a second time, THE database SHALL still hold 20 products in 4 categories.

---

### Requirement 18: Document How to Run the Shop

**User Story:** As a reviewer of the specs, I want one README, so that I can run the shop and its tests.

#### Acceptance Criteria

1. THE README SHALL give, in this order, the commands to start Postgres, migrate, seed, start the backend, start the frontend and run both test suites.

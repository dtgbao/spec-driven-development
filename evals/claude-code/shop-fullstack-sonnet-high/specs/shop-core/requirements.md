# Requirements Document

## Introduction

A guest shopper with no account needs a small, realistic web shop: browse and search products, fill a cart, check out with a fake payment, and see past orders. The repo is empty today. The shop is a fixture that the spec-driven-development plugin later reads and extends, so it must stay small.

### Constraints

- Stack: Postgres in Docker Compose with Alembic; FastAPI, SQLAlchemy, Pydantic, pytest; Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui, Vitest.
- Docker runs only Postgres. No external service.
- Each dependency has a pinned version.
- Money is NUMERIC(10,2) in Postgres, Decimal in Python, a decimal string in JSON.
- The shop has one currency, USD. The Shop UI shows an amount as "$44.98".
- The price and cart logic of the Shop UI is in `frontend/lib/`, and Vitest tests it with no browser.
- Each table change has its own Alembic migration.
- The README gives the steps: start Postgres, migrate, seed, start both servers, run the tests.
- `cd backend && pytest` and `cd frontend && npx vitest run` both pass.

### Out of scope

- Stock reservation during checkout.
- Discount codes.
- Admin role and product management.
- Back-in-stock waitlist.
- User accounts and login.
- Pagination and category filters in the catalog.
- A real payment provider.

## Glossary

| Term | Definition |
|------|-----------|
| **Shop API** | The FastAPI backend in `backend/`. |
| **Shop UI** | The Next.js frontend in `frontend/`. |
| **Seed Script** | The backend command that loads the catalog into Postgres. |
| **Guest Session** | A shopper with no account, known only by a random session ID. |
| **Session Cookie** | The HTTP-only cookie that holds the session ID. |
| **Category** | A named group of products. |
| **Product** | An item for sale, with a name, a price, a Category and a Stock. |
| **Stock** | The count of units of a Product that the shop can sell. |
| **Cart** | The Cart Lines of one Guest Session, stored in Postgres. |
| **Cart Line** | One Product in a Cart, with a quantity of 1 or more. |
| **Line Total** | The unit price of a Product times the quantity of its line. |
| **Cart Total** | The sum of the Line Totals of a Cart. |
| **Shipping Address** | Full name, street, city, postal code and country. |
| **Fake Payment** | A backend function that accepts each payment and calls no external service. |
| **Order** | The paid result of a checkout: lines, unit prices, Shipping Address and total. |

## Requirements

### Requirement 1: Seed the Catalog

**User Story:** As a developer, I want a seeded catalog, so that the shop has products to show.

#### Acceptance Criteria

1. WHEN the Seed Script runs on an empty database, THE Seed Script SHALL create 4 Categories.
2. WHEN the Seed Script runs on an empty database, THE Seed Script SHALL create 20 Products, each in one of the 4 Categories.
3. THE Seed Script SHALL give each Product a name, a price above 0.00 and a Stock of 0 or more.
4. WHEN the Seed Script runs a second time, THE Seed Script SHALL leave exactly 20 Products and 4 Categories.

---

### Requirement 2: List the Products

**User Story:** As a guest shopper, I want to see all products, so that I can select one.

#### Acceptance Criteria

1. WHEN the shopper asks for the product list, THE Shop API SHALL return all Products in one response, ordered by name.
2. THE Shop API SHALL give each listed Product its ID, name, price, Category name and Stock.
3. WHEN the shopper opens the home page, THE Shop UI SHALL show each Product with its name, its price and a link to its product page.

---

### Requirement 3: Search Products by Name

**User Story:** As a guest shopper, I want to search by name, so that I find a product without reading the full list.

#### Acceptance Criteria

1. WHEN the shopper searches with a text, THE Shop API SHALL return each Product whose name contains the text, with letter case ignored.
2. WHEN the shopper searches with "MUG", THE Shop API SHALL return a Product named "Coffee Mug".
3. IF no Product name contains the text, THEN THE Shop API SHALL return an empty list.
4. WHEN the search text is empty, THE Shop API SHALL return all Products.

---

### Requirement 4: Show a Product Page

**User Story:** As a guest shopper, I want a page for one product, so that I see its details before I buy it.

#### Acceptance Criteria

1. WHEN the shopper opens the page of a Product, THE Shop UI SHALL show its name, Category, price, Stock and an "Add to cart" button.
2. IF the Product ID does not exist, THEN THE Shop API SHALL return HTTP 404.
3. IF the Product ID does not exist, THEN THE Shop UI SHALL show "Product not found".

---

### Requirement 5: Identify the Guest Session

**User Story:** As a guest shopper, I want the shop to remember my cart, so that I need no account.

#### Acceptance Criteria

1. WHEN a cart or checkout request has no Session Cookie, THE Shop API SHALL set a Session Cookie with a new random session ID.
2. WHEN a request has a valid Session Cookie, THE Shop API SHALL use that Guest Session and set no new cookie.
3. IF the Session Cookie holds an unknown session ID, THEN THE Shop API SHALL set a Session Cookie with a new random session ID.
4. THE Shop API SHALL show each Guest Session only its own Cart and Orders.

---

### Requirement 6: Add a Product to the Cart

**User Story:** As a guest shopper, I want to add a product to my cart, so that I can buy it later.

#### Acceptance Criteria

1. WHEN the shopper adds a Product with quantity N, THE Shop API SHALL store a Cart Line with that Product and quantity N.
2. WHEN the shopper adds a Product that is already in the Cart, THE Shop API SHALL add N to the quantity of the existing Cart Line.
3. IF the quantity is less than 1, THEN THE Shop API SHALL return HTTP 422 and leave the Cart unchanged.
4. IF the Product does not exist, THEN THE Shop API SHALL return HTTP 404 and leave the Cart unchanged.

---

### Requirement 7: Refuse a Cart Quantity Above Stock

**User Story:** As a guest shopper, I want the cart to hold only what the shop can sell, so that checkout does not fail later.

#### Acceptance Criteria

1. IF an add or a change makes a Cart Line quantity more than the Stock, THEN THE Shop API SHALL return HTTP 409 and leave the Cart unchanged.
2. WHEN an add or a change makes a Cart Line quantity equal to the Stock, THE Shop API SHALL accept it.
3. WHILE the Stock of a Product is 0, THE Shop UI SHALL show "Out of stock" and disable its "Add to cart" button.

---

### Requirement 8: Change the Quantity of a Cart Line

**User Story:** As a guest shopper, I want to change a quantity, so that I buy the number of units that I need.

#### Acceptance Criteria

1. WHEN the shopper sets the quantity of a Cart Line to N of 1 or more, THE Shop API SHALL store quantity N.
2. IF the new quantity is less than 1, THEN THE Shop API SHALL return HTTP 422 and keep the old quantity.
3. IF the Product is not in the Cart, THEN THE Shop API SHALL return HTTP 404.

---

### Requirement 9: Remove a Cart Line

**User Story:** As a guest shopper, I want to remove a product from my cart, so that I do not buy it.

#### Acceptance Criteria

1. WHEN the shopper removes a Cart Line, THE Shop API SHALL delete that Cart Line from the Cart.
2. IF the Product is not in the Cart, THEN THE Shop API SHALL return HTTP 404.

---

### Requirement 10: Show the Cart and Its Total

**User Story:** As a guest shopper, I want to see my cart and its total, so that I know what I pay.

#### Acceptance Criteria

1. WHEN the shopper opens the cart, THE Shop UI SHALL show each Cart Line with its name, unit price, quantity and Line Total.
2. WHEN the Cart holds 2 units at 19.99 and 1 unit at 5.00, THE Shop API SHALL return a Cart Total of "44.98".
3. THE Shop API SHALL return each amount as a decimal string with 2 decimal places.
4. WHILE the Cart is empty, THE Shop UI SHALL show "Your cart is empty" and no checkout button.

---

### Requirement 11: Check Out the Cart

**User Story:** As a guest shopper, I want to check out with my shipping address, so that I get my products.

#### Acceptance Criteria

1. WHEN the shopper checks out a non-empty Cart with a complete Shipping Address, THE Shop API SHALL create an Order with the Cart Lines, their unit prices, the Shipping Address and the Cart Total.
2. WHEN the Shop API creates an Order, THE Shop API SHALL decrease the Stock of each Product by the quantity of its line.
3. WHEN the Shop API creates an Order, THE Shop API SHALL empty the Cart of the Guest Session.
4. WHEN the Shop API creates an Order, THE Shop UI SHALL show the Order ID and the Order total.

---

### Requirement 12: Take the Fake Payment

**User Story:** As a guest shopper, I want the payment step to succeed, so that I can finish a test order.

#### Acceptance Criteria

1. WHEN checkout calls the Fake Payment with an Order total, THE Fake Payment SHALL return a success result.
2. WHEN the Fake Payment returns success, THE Shop API SHALL store the Order with the status "paid".

---

### Requirement 13: Refuse an Incomplete Shipping Address

**User Story:** As a guest shopper, I want to know which address field is missing, so that my order reaches me.

#### Acceptance Criteria

1. IF a Shipping Address field is empty or holds only spaces, THEN THE Shop API SHALL return HTTP 422 that names the field.
2. IF the Shipping Address is incomplete, THEN THE Shop API SHALL create no Order and leave the Cart unchanged.
3. IF the Shop API refuses the Shipping Address, THEN THE Shop UI SHALL show the error next to the named field.

---

### Requirement 14: Refuse Checkout of an Empty Cart

**User Story:** As a guest shopper, I want a clear refusal, so that I do not create an empty order.

#### Acceptance Criteria

1. IF the Cart has no Cart Line at checkout, THEN THE Shop API SHALL return HTTP 400 and create no Order.

---

### Requirement 15: Refuse Checkout Above Stock

**User Story:** As a guest shopper, I want checkout to refuse units that are sold out, so that the shop does not sell what it does not have.

#### Acceptance Criteria

1. IF a Cart Line quantity is more than the Stock at checkout, THEN THE Shop API SHALL return HTTP 409 that names the Product.
2. IF the Shop API refuses a checkout for Stock, THEN THE Shop API SHALL create no Order and change no Stock.
3. THE Shop API SHALL keep each Stock at 0 or more.

---

### Requirement 16: Show the Order History

**User Story:** As a guest shopper, I want to see my past orders, so that I know what I bought.

#### Acceptance Criteria

1. WHEN the shopper opens the order history, THE Shop API SHALL return the Orders of the Guest Session, newest first.
2. THE Shop API SHALL give each Order its ID, date, status, total and lines.
3. IF the Guest Session has no Order, THEN THE Shop UI SHALL show "No orders yet".

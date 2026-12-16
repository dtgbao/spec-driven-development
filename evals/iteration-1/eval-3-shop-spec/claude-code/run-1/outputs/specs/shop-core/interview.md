## 2026-12-15T04:59:54Z

Q: Which decisions settle the open points (session, stock, out of stock, money, address, search)?
A: Yes, the intent is correct. Decide the open points in requirements.md like this: 1. The backend issues a random session ID in an HTTP-only cookie on the first cart request. 2. Payment success decrements stock. Checkout refuses a line whose quantity is more than the stock, and the cart cannot hold more than the stock. 3. A product with stock 0 shows 'Out of stock' and cannot go in the cart. 4. Money: NUMERIC(10,2) in Postgres, Decimal in Python, decimal strings in JSON. Currency USD, shown as $44.98. 5. Shipping address: full name, street, city, postal code, country. Search is a case-insensitive substring of the product name, with no pagination.

## 2026-12-15T05:02:12Z

Q: Do you accept an order total with no tax and no shipping fee (sum of the line totals)?
A: Yes. The total is the sum of the line totals, with no tax and no shipping fee.

## 2026-12-15T05:10:03Z

Q: Do you accept pytest and Vitest only, with no Playwright end-to-end tests?
A: I want end-to-end tests for the critical flow: browse, add to cart, check out, see the order. They stay optional.

## 2026-12-15T05:11:17Z

Q: Do you accept Playwright as the end-to-end framework?
A: Yes, Playwright.

## 2026-12-15T05:18:47Z

Q: Do you accept setting the START command `docker compose up -d --wait` after wave 0?
A: Yes, set it after wave 0.


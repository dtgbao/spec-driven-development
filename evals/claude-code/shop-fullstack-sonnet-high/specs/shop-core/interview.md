## 2026-12-15T03:17:11Z

Q: Open points the prompt does not answer: stock decrement and insufficient stock, shipping address fields, search semantics and pagination, session issuing, money representation. How should requirements.md decide them?
A: Decide the open points in requirements.md like this: 1. Payment success decrements stock. Checkout refuses a line whose quantity is more than the stock, and the cart cannot hold more than the stock. 2. Shipping address: full name, street, city, postal code, country. 3. Search: case-insensitive substring of the product name, no pagination. 4. The backend issues a random session ID in an HTTP-only cookie on the first cart request. 5. Money: NUMERIC(10,2) in Postgres, Decimal in Python, decimal strings in JSON.

## 2026-12-15T03:19:01Z

Q: Which currency, and how does the UI show prices? Recommended: USD shown as $44.98, JSON carries decimal strings.
A: USD, shown as $44.98.

## 2026-12-15T03:24:31Z

Q: Which runtime lines should the design pin? Recommended: Python 3.13, Node 24 LTS and postgres:17, each with exact package pins. Alternative: newest lines (Python 3.14, postgres:18).
A: Recommended: Python 3.13, Node 24 LTS and postgres:17, with exact package pins.

## 2026-12-15T03:34:49Z

Q: Which library should the property tests P1-P3 use? Recommended: Hypothesis, pinned in the backend test extra. Alternative: hand-written generated-input loops with no new package.
A: Hypothesis, pinned in the backend test extra.


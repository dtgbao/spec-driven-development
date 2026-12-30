# Exploration: order-refund

**Test command:** `python3 -m unittest tests.test_order` (exit 0, 1 test). `uv run pytest` runs all tests, and it needs an empty PostgreSQL
**Stack:** Python 3.12 with FastAPI 0.115.12, SQLAlchemy 2.0.40 with psycopg 3, httpx 0.28.1, PostgreSQL 17
**Standards:** none
**ADRs:** none

## How it works today
- `POST /orders/{order_id}/pay` charges the payment provider during the request, then marks the order as paid. `app/orders/application/use_cases/pay_order.py:12`
- An order is `new` or `paid`. It can be paid one time. `app/orders/domain/order.py:16`
- The order keeps the ID and the time of its payment. `migrations/001_orders.sql:1`
- A job of the table `jobs` goes into the same transaction as the order. `app/orders/application/use_cases/pay_order.py:19`
- A second process runs the jobs, one at a time. The only kind is the confirmation email. `app/worker.py:30`
- A job with an error runs again after a wait. After 5 attempts it is `dead`. `app/worker.py:44`
- The payment provider has a call for refunds with an idempotency key. The service does not use it. `README.md:24`

## Why it is so
- unknown

## What the change can touch
- The rules and the states of an order `app/orders/domain/order.py:16`
- The adapter of the payment provider `app/orders/infrastructure/http_payment_gateway.py:16`
- The worker and its kinds of jobs `app/worker.py:30`
- The routes of an order `app/orders/presentation/router.py:33`
- The tables `migrations/001_orders.sql:1`

## Not answered by the code
- How old a payment can be for a refund.
- What happens after the last attempt.

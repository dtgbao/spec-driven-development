# Orders

The order service of a small web shop. A client creates an order and pays it. The customer gets a confirmation by email.

- `uvicorn app.main:app` starts the API.
- `python -m app.worker` starts the worker. It runs the jobs of the table `jobs`.
- `DATABASE_URL`, `PAYMENTS_URL`, `PAYMENTS_KEY` and `SMTP_HOST` are the settings. `migrations/` has the tables for PostgreSQL 17.
- `python3 -m unittest tests.test_order` tests the rules of an order. It needs no install.
- `DATABASE_URL=... uv run pytest` runs all tests on an empty database, with the other settings.

## Structure

DDD + Hexagonal. Each module, such as `orders/`, has four folders:

| Folder | Holds | Can import |
|---|---|---|
| `domain/` | The rules, the errors and the ports | `shared/exceptions.py` |
| `application/` | The use cases | `domain/`, `shared/unit_of_work.py` |
| `infrastructure/` | The adapter of each port | `domain/`, `db.py` |
| `presentation/` | The routes, and the place that connects the adapters | `application/`, `infrastructure/`, the errors of `domain/` |

A use case commits one time, as its last step. `save` of a repository does not commit. A job that a use case adds is in the same transaction.

## Payment provider

| Call | Body | Answers |
|---|---|---|
| `POST /v1/payments` | `token`, `cents` | 201 with `id`. 402 with `code`, such as `card_declined` |
| `POST /v1/refunds` | `payment_id`, `cents` | 201 with `id`. 422 with `code`, such as `account_closed` |

Each call needs the header `Idempotency-Key`. The same key gives the same answer, and no money moves again. Each answer has the header `Request-Id`. A 5xx or a timeout can come at each call.

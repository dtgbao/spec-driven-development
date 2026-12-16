# Task 13: Document how to run the shop

Spec: .specs/shop-core
Kind: behavior

_Requirements: 18.1_
- 13.1 Write failing tests (TC-57)
- 13.2 Write `README.md`: Postgres, migrate, seed, backend, frontend, tests
**Acceptance:** the README gives the seven commands in the order of TC-57.
- _Design: Systems Touched; TC-57_
- _Files: backend/tests/test_readme.py, README.md_
- _Verify: `cd backend && .venv/bin/pytest tests/test_readme.py`_

## Commands

- `RED`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py red shop-core 13`
- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 13`

## Criteria

- 18.1 THE README SHALL give, in this order, the commands to start Postgres, migrate, seed, start the backend, start the frontend and run both test suites.

## Test cases

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-57 | S5 | Read `README.md` | in order: `docker compose up -d`, `alembic upgrade head`, `python -m app.seed`, `uvicorn app.main:app`, `npm run dev`, `pytest`, `npx vitest run` | 18.1 |

- **S5** (small): the text of `README.md`, read by `backend/tests/test_readme.py`. Catches: missing or misordered commands. Misses: commands that fail.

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

## Design: Systems Touched

| System | File | Change |
|--------|------|--------|
| Database | `docker-compose.yml` | New. Service `db`, image `postgres:17.4`, user, password and database `shop` |
| Test database | `db/init/create-test-db.sql` | New. `CREATE DATABASE shop_test`, mounted in `/docker-entrypoint-initdb.d` |
| Migrations | `backend/alembic.ini`, `backend/alembic/env.py` | New. Read `DATABASE_URL` |
| Migrations | `backend/alembic/versions/0001_…` to `0006_…` | New. One table each |
| Backend app | `backend/app/main.py`, `db.py`, `models.py`, `schemas.py` | New |
| Guest session | `backend/app/session.py` | New. Dependency `guest_session` |
| Routes | `backend/app/catalog.py`, `cart.py`, `checkout.py`, `orders.py` | New |
| Fake payment | `backend/app/payment.py` | New. `charge` |
| Seed | `backend/app/seed.py` | New. `python -m app.seed` |
| Backend config | `backend/requirements.txt`, `backend/pytest.ini` | New. Pinned versions, `pythonpath = .` |
| Backend tests | `backend/tests/` | New |
| Frontend config | `frontend/package.json`, `next.config.ts`, `vitest.config.ts` | New |
| Frontend logic | `frontend/lib/` | New. Money, cart, address, API client, types |
| Frontend pages | `frontend/app/`, `frontend/components/` | New |
| Frontend tests | `frontend/tests/` | New. `vitest.config.ts` excludes `e2e/` |
| E2E tests | `frontend/playwright.config.ts`, `frontend/e2e/` | New. Optional. `npx playwright test` |
| README | `README.md` | New |

## Full test commands

None yet. The last task runs the suites that the tasks create.

`spec.py` runs `docker compose up -d --wait db` before each verify command. Do not run it in the verify command.

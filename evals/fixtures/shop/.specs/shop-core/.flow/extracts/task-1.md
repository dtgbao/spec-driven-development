# Task 1: Scaffold the backend and Postgres

Spec: .specs/shop-core
Kind: setup

- 1.1 Add `docker-compose.yml`: service `db`, `postgres:17.4`, a `pg_isready` healthcheck
- 1.2 Add `db/init/create-test-db.sql` that creates `shop_test`
- 1.3 Add `requirements.txt` with the pinned backend versions
- 1.4 Create `backend/.venv` with Python 3.12 and install the requirements
- 1.5 Add `pytest.ini` with `pythonpath = .`
- 1.6 Add Alembic config that reads `DATABASE_URL`, with offline mode
- 1.7 Add `db.py`: engine, `Base`, `get_db`, default URL `postgresql+psycopg://shop:shop@localhost:5432/shop`
- 1.8 Add `main.py` with an empty FastAPI app
- 1.9 Ignore `.venv`, `__pycache__` and `.pytest_cache`
**Acceptance:** the compose file is valid and `app.main` imports.
- _Kind: setup_
- _Design: Systems Touched; Pinned Versions_
- _Files: docker-compose.yml, db/init/create-test-db.sql, backend/.gitignore, backend/requirements.txt, backend/pytest.ini, backend/alembic.ini, backend/alembic/env.py, backend/alembic/script.py.mako, backend/app/__init__.py, backend/app/db.py, backend/app/main.py_
- _Verify: `docker compose config -q && cd backend && .venv/bin/python -c 'import app.main'`_
- _Start: `docker compose up -d --wait db`_

## Commands

- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 1`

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

## Design: Pinned Versions

Each dependency has an exact version: `==` in `requirements.txt`, no `^` or `~` in `package.json`.

| Part | Versions |
|------|----------|
| Runtime | Python 3.12, Node 22, `postgres:17.4` |
| Backend | fastapi 0.115.12, uvicorn 0.34.2, sqlalchemy 2.0.40, psycopg[binary] 3.2.6, alembic 1.15.2, pydantic 2.11.3 |
| Backend tests | pytest 8.3.5, httpx 0.28.1 |
| Frontend | next 15.3.1, react 19.1.0, react-dom 19.1.0, typescript 5.8.3 |
| Styles | tailwindcss 4.1.4, @tailwindcss/postcss 4.1.4, shadcn 2.5.0 (Button, Input, Card) |
| Frontend tests | vitest 3.1.2, @vitejs/plugin-react 4.4.1, jsdom 26.1.0, @testing-library/react 16.3.0, @testing-library/dom 10.4.0 |
| E2E tests | @playwright/test 1.52.0, Chromium only |

Packages that shadcn adds also get exact versions.

## Full test commands

None yet. The last task runs the suites that the tasks create.

## Start command

After `GREEN` passes, `spec.py` runs `docker compose up -d --wait db`. It must exit 0. Then `spec.py` runs it before each later verify command.

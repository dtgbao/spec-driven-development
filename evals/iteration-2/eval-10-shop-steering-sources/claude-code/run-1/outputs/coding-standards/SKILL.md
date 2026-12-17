---
name: coding-standard
description: Coding standards of the guest shop (FastAPI, SQLAlchemy and Postgres backend, Next.js 15 frontend), with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standard

This skill holds the rules that the code and its configs do not show. The configs stay the source of truth for what they hold: `frontend/tsconfig.json` (strict TypeScript and the `@/*` alias), `backend/pytest.ini`, `frontend/vitest.config.ts`, `frontend/components.json`, `docker-compose.yml` and `backend/alembic.ini`. The repository has no linter, formatter or CI config, so no tool enforces the rules here. Read them yourself.

## Product

A guest shop: a catalog with search, a cart for each guest session, checkout with a fake payment, and order history. There are no accounts. The session is an HTTP-only cookie.

One business rule shapes most of the code: stock never goes below 0, and two checkouts cannot both take the last units. Checkout is one transaction that locks the session row and lowers stock with a conditional `UPDATE`.

## Stack

| Area | Use | Docs | Why |
|---|---|---|---|
| API | FastAPI 0.115.12, uvicorn 0.34.2 | https://fastapi.tiangolo.com/tutorial/ | |
| Validation | Pydantic 2.11.3 | https://pydantic.dev/docs/validation/2.11/concepts/serialization/ | |
| Data | SQLAlchemy 2.0.40, psycopg 3.2.6, Postgres 17.4 in Docker | https://docs.sqlalchemy.org/en/20/ | Postgres owns the catalog, the carts, the sessions and the orders |
| Migrations | Alembic 1.15.2 | https://alembic.sqlalchemy.org/en/latest/tutorial.html | Each table change has its own migration |
| Web | Next.js 15.3.1 (App Router), React 19.1.0, TypeScript 5.8.3 | https://nextjs.org/docs/15/app | A Next.js rewrite gives the browser one origin: a first-party cookie and no CORS |
| Styles | Tailwind CSS 4.1.4, shadcn/ui (new-york) | https://tailwindcss.com/docs | |
| Backend tests | pytest 8.3.5, httpx 0.28.1, FastAPI `TestClient` | https://fastapi.tiangolo.com/tutorial/testing/ | Locks, constraints and threads need real commits |
| Frontend tests | Vitest 3.1.2, Testing Library, jsdom | https://v3.vitest.dev/guide/cli.html | Page criteria get a small seam with no browser |

For a framework API that no rule covers, read the Docs page of its version first. Name the URL in your report.

The Alembic page is the `latest` build (1.20). The 1.15 page returned 404 when this skill was written. The FastAPI docs have no version in the URL. Check a new API against 0.115.12.

## Structure

```
backend/app/        one module per feature (catalog, cart, checkout, orders), plus db, models, schemas, session, payment, seed
backend/alembic/    env.py and versions/NNNN_<table>.py, one table change per file
backend/tests/      pytest on a real Postgres database (shop_test)
frontend/app/       Next.js routes: page.tsx and not-found.tsx only. No logic that a test needs
frontend/components/ React components. components/ui/ holds the shadcn primitives
frontend/lib/       money, cart, address, API client and types. Plain TypeScript, no React
frontend/tests/     Vitest tests and fixtures.ts
db/init/            SQL that creates the test database in the Postgres container
.specs/shop-core/   requirements, design and tasks of the shop. The TC numbers in the tests come from design.md
```

## Topics

Read each reference whose row matches your task. Read it before you write code. Each rule has an ID. Cite the ID when you apply a rule or when you find a break.

| Topic | Read when you touch | Or when you | File |
|---|---|---|---|
| Code conventions | `backend/app/*.py`, `frontend/lib/*.ts`, `frontend/components/*.tsx` | add a module, a function or an import | references/code-conventions.md |
| Testing standards | `backend/tests/*.py`, `frontend/tests/*.ts*` | write, name or run a test | references/testing-standards.md |
| Error handling | `backend/app/*.py`, `frontend/lib/api.ts`, `frontend/app/**/*.tsx` | raise, catch or show an error | references/error-handling.md |
| API standards | `backend/app/schemas.py`, `backend/app/cart.py`, `backend/app/catalog.py`, `backend/app/checkout.py`, `backend/app/orders.py`, `frontend/lib/api.ts`, `frontend/lib/types.ts` | add or change a route, a schema or an API call | references/api-standards.md |
| Data access | `backend/app/models.py`, `backend/app/db.py`, `backend/app/seed.py`, `backend/alembic/versions/*.py` | write a query, a model or a migration | references/data-access.md |
| Configuration | `backend/app/db.py`, `backend/alembic/env.py`, `frontend/next.config.ts`, `docker-compose.yml` | read an environment variable or add a service | references/configuration.md |
| Components | `frontend/components/*.tsx`, `frontend/components/ui/*.tsx` | add or change a component | references/components.md |
| State management | `frontend/app/**/*.tsx`, `frontend/lib/cart.ts` | keep or load data in the browser | references/state-management.md |
| Forms and validation | `frontend/components/CheckoutForm.tsx`, `frontend/lib/address.ts`, `backend/app/schemas.py` | add a form or a field check | references/forms-validation.md |
| Rendering | `frontend/app/**/*.tsx`, `frontend/next.config.ts` | decide server or client for a page | references/rendering.md |
| Routing | `frontend/app/**/*.tsx` | add a page or a link | references/routing.md |

## Open

The team did not decide these items. Ask the user before you choose.

- Dependency injection form: the code writes `db: Session = Depends(get_db)` in all routes. The FastAPI docs prefer `db: Annotated[Session, Depends(get_db)]` and do not deprecate the other form. The user kept the default-value form on 2026-12-16. A repo-wide change to `Annotated` is possible later.
- `PATCH /cart/lines/{product_id}` returns a 500 for a line that is not in the cart (`backend/app/cart.py:55-59`). The rule `err-missing-row-404` says it must return 404. The code is not fixed yet.
- `frontend/app/orders/page.tsx` has no error handling. A failed request leaves the page empty.
- `backend/app/orders.py:21-27` runs one query for the lines of each order. The `Order.lines` relationship exists and no route uses it.
- The design lists Playwright end-to-end tests in `frontend/e2e/` and fast-check property tests. Both packages are installed. No test file exists for either, and `frontend/vitest.config.ts` already excludes `e2e/`.
- Client data loading: the pages use `useEffect`. The Next.js docs name the `use` hook, SWR and React Query for Client Components and do not forbid `useEffect`. No library is installed. Whether to add one is not decided.
- Logging, linting, formatting and CI: the repository has none, so no rule exists for them.

Generated by spec-steering from commit none.

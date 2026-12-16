---
name: coding-standard
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standard

This skill holds the rules that the code and its configs do not show. The configs stay the source of truth for what they hold: `frontend/tsconfig.json` (compiler and the `@/` alias), `frontend/vitest.config.ts` (test environment), `frontend/components.json` (shadcn), `backend/pytest.ini`, `backend/alembic.ini` and `docker-compose.yml`.

## Product

A small guest shop: a catalog with search, a cart for each guest session, checkout with a fake payment, and order history. There are no accounts. The rule that shapes the code most: the stock of a product never goes below 0, also when two checkouts run at the same time. Postgres, not the app, has the last word on it.

## Stack

| Area | Use | Docs | Why |
|---|---|---|---|
| API | FastAPI 0.115.12, uvicorn 0.34.2 | https://fastapi.tiangolo.com/ | |
| Validation | Pydantic 2.11.3 | https://pydantic.dev/docs/validation/2.11/ | |
| Data | SQLAlchemy 2.0.40 (sync), psycopg 3.2.6, Postgres 17.4 | https://docs.sqlalchemy.org/en/20/ | Locks, constraints and threads need a real Postgres, also in tests |
| Migrations | Alembic 1.15.2 | https://alembic.sqlalchemy.org/en/latest/ | |
| Web | Next.js 15.3.1 (App Router), React 19.1.0 | https://nextjs.org/docs/15 | A rewrite of `/api/*` gives the browser one origin, so the cookie is first-party and there is no CORS |
| Language | TypeScript 5.8.3 | https://www.typescriptlang.org/docs/ | |
| Styles | Tailwind CSS 4.1.4, shadcn/ui 2.5.0 | https://tailwindcss.com/docs | |
| Backend tests | pytest 8.3.5, httpx 0.28.1 | https://docs.pytest.org/en/8.3.x/ | |
| Frontend tests | Vitest 3.1.2, Testing Library (React 16.3.0), jsdom 26.1.0 | https://vitest.dev/guide/ | |
| E2E tests | Playwright 1.52.0 (planned, optional) | https://playwright.dev/docs/intro | |

For a framework API that no rule covers, read the Docs page of its version first. Name the URL in your report.

## Structure

```
backend/app/        FastAPI app. One router module for each feature (catalog, cart, checkout, orders), and the shared db, models, schemas, session. No frontend code.
backend/alembic/    Migrations, one numbered file for each change. The schema comes only from here.
backend/tests/      pytest on the real shop_test database. One file for each feature.
frontend/app/       Next.js routes: page.tsx files that fetch data or hold page state. No markup that a component can own.
frontend/components/  React components. ui/ holds the shadcn primitives.
frontend/lib/       Pure logic: money, cart, address, the API client, types. No JSX.
frontend/tests/     Vitest tests and the shared fixtures.
db/init/            SQL that Docker runs when it creates the database.
.specs/shop-core/   Requirements, design and tasks. The test case IDs come from here.
```

## Topics

Read each reference whose row matches your task. Read it before you write code. Each rule has an ID. Cite the ID when you apply a rule or when you find a break.

| Topic | Read when you touch | Or when you | File |
|---|---|---|---|
| Code conventions | `backend/app/*.py`, `frontend/lib/*.ts`, `frontend/components/*.tsx` | name a file, a module or an export | references/code-conventions.md |
| API standards | `backend/app/main.py`, `backend/app/schemas.py`, `backend/app/catalog.py`, `backend/app/cart.py`, `backend/app/checkout.py`, `backend/app/orders.py` | add or change an endpoint or a schema | references/api-standards.md |
| Data access | `backend/app/models.py`, `backend/app/db.py`, `backend/app/seed.py`, `backend/alembic/versions/*.py` | write a query, a transaction or a migration | references/data-access.md |
| Configuration | `backend/app/db.py`, `backend/alembic/env.py`, `frontend/next.config.ts` | add or read an environment variable | references/configuration.md |
| Components | `frontend/components/*.tsx`, `frontend/components/ui/*.tsx` | add or change a React component | references/components.md |
| State management | `frontend/lib/*.ts`, `frontend/app/cart/page.tsx`, `frontend/app/orders/page.tsx` | fetch data, hold state or compute a price | references/state-management.md |
| Forms and validation | `frontend/components/CheckoutForm.tsx`, `frontend/components/SearchForm.tsx`, `frontend/lib/address.ts` | add a form or a validation | references/forms-validation.md |
| Rendering | `frontend/app/**/page.tsx`, `frontend/app/layout.tsx` | add a page, or decide server or client | references/rendering.md |
| Routing | `frontend/next.config.ts`, `frontend/app/**/page.tsx` | add a route, a link or a call to `/api` | references/routing.md |
| Security policies | `backend/app/session.py`, `backend/app/checkout.py`, `backend/app/catalog.py` | touch the session, the cookie, money or user input | references/security-policies.md |
| Error handling | `frontend/lib/api.ts`, `frontend/app/checkout/page.tsx`, `backend/app/cart.py` | refuse a request or show an error | references/error-handling.md |
| Testing standards | `backend/tests/*.py`, `frontend/tests/*`, `README.md` | write or run a test | references/testing-standards.md |
| Deployment workflow | `docker-compose.yml`, `db/init/*.sql`, `backend/requirements.txt`, `frontend/package.json` | add a dependency, a service or a start step | references/deployment-workflow.md |

Generated by spec-steering before the first commit.

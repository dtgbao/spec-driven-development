# Task 2: Scaffold the frontend

Spec: .specs/shop-core
Kind: setup

- 2.1 Add `package.json` with exact versions, and run `npm install`
- 2.2 Pin fast-check 4.1.1 and @playwright/test 1.52.0 as dev dependencies
- 2.3 Add `next.config.ts` with the `/api/*` rewrite to `BACKEND_URL`
- 2.4 Add Tailwind and shadcn: Button, Input, Card
- 2.5 Add `vitest.config.ts`: jsdom, React plugin, `globals: true`, exclude `e2e/`
- 2.6 Add the root layout that loads `globals.css`
- 2.7 Add `lib/types.ts` with the snake_case keys of the schemas
- 2.8 Ignore `node_modules`, `.next` and `next-env.d.ts`
**Acceptance:** the TypeScript check passes and Vitest starts.
- _Kind: setup_
- _Design: Systems Touched; Pinned Versions; Shape A_
- _Files: frontend/.gitignore, frontend/package.json, frontend/package-lock.json, frontend/tsconfig.json, frontend/next.config.ts, frontend/postcss.config.mjs, frontend/vitest.config.ts, frontend/components.json, frontend/app/layout.tsx, frontend/app/globals.css, frontend/lib/utils.ts, frontend/lib/types.ts, frontend/components/ui/button.tsx, frontend/components/ui/input.tsx, frontend/components/ui/card.tsx_
- _Verify: `cd frontend && npx tsc --noEmit && npx vitest run --passWithNoTests`_

## Commands

- `GREEN`: `python3 @PLUGIN@/skills/spec-flow/scripts/spec.py green shop-core 2`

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

## Design: Shape A: Next.js proxy (selected)

```ts
// next.config.ts
rewrites: async () => [{ source: "/api/:path*", destination: "http://localhost:8000/:path*" }]
// browser: fetch("/api/cart")                  -> cookie of localhost:3000
// server:  fetch(`${BACKEND_URL}/products`)    -> no cookie needed
```

## Full test commands

None yet. The last task runs the suites that the tasks create.

`spec.py` runs `docker compose up -d --wait db` before each verify command. Do not run it in the verify command.

# Exploration: shop-core

**Test command:** `cd backend && pytest` and `cd frontend && npx vitest run` (given by the user in the request; no test suite exists yet, as `backend/` and `frontend/` are absent)

## How it works today
- The repo has no commits: `git log` fails with "current branch 'main' does not have any commits yet".
- Files in the target folder are only `.specs/shop-core/{brief.md,request.md,state.json,.lock}`, `.specs/.gitignore`, and `.claude/`.
- No application code, migrations, docker-compose file, README, package.json, or pyproject exists. Greenfield.
- No `AGENTS.md` exists in the repo, although `/Users/baodang/.claude/CLAUDE.md` imports `@AGENTS.md`.
- The request defines the stack: Postgres in Docker with Alembic; FastAPI, SQLAlchemy, Pydantic, pytest; Next.js App Router, TypeScript, Tailwind, shadcn/ui, Vitest `.specs/shop-core/request.md:5-8`.
- Scope is 5 features: catalog (list, search by name, product page), cart per guest session in Postgres, checkout (shipping address, total, fake always-succeed payment), order history per session, seed data of 20 products in 4 categories with stock counts `request.md:10-15`.
- Out of scope: stock reservation, discount codes, admin role, back-in-stock waitlist `request.md:19-23`.
- Design rules: Docker runs only Postgres; fake payment is a function; pin every dependency; price and cart logic in `frontend/lib/`; one Alembic migration per table change; one task writes the README `request.md:25-31`.
- Required test commands: `cd backend && pytest` and `cd frontend && npx vitest run` `request.md:29`.
- Stop rules: use only the spec-driven-development plugin (not `sdd`); stop at each gate; stop after tasks.md approval and do not run `/spec-flow run` `request.md:33-36`.

## Why it is so
- Fixture app for testing the spec-driven-development plugin, which later explores it and adds features; it must be small and realistic `request.md:1`.
- Out-of-scope items are reserved for later specs (the plugin's future feature work) `request.md:19`.
- Git history: none, so no commit-level reasons exist. unknown

## What the change can touch
- New: `backend/` (FastAPI app, SQLAlchemy models, Alembic migrations, pytest), `frontend/` (Next.js, `frontend/lib/`, Vitest), `docker-compose.yml`, `README.md`, seed script. None exist yet.
- Spec artifacts under `.specs/shop-core/` (`state.json`, `.lock` are managed by the spec tool).

## Not answered by the code
- Nothing to read in code. Items the request leaves open, for the user:
  - Python and Node versions, and the Postgres image version to pin.
  - Money representation (integer cents vs Decimal) and currency.
  - How the guest session is identified (cookie name, header, lifetime) and who issues it.
  - Whether checkout fails when stock is insufficient, and whether it decrements stock (reservation is out of scope, but decrement on order is not stated).
  - Required shipping address fields and validation.
  - Search semantics (case-insensitive substring vs full-text) and whether the list is paginated or filterable by category.
  - Whether `AGENTS.md` should be created.

# Exploration: shop-core

**Test command:** none (no backend or frontend exists yet; the request names `cd backend && pytest` and `cd frontend && npx vitest run` as the future commands)
**Start:** none today (future: docker compose with Postgres only)

## How it works today
- The repo is greenfield. `git log` fails: branch `main` has no commits.
- The only files are `.specs/shop-core/{brief.md,request.md,state.json,.lock}` and `.specs/.gitignore`. `.claude/` is empty.
- There is no `backend/`, `frontend/`, docker compose file, Alembic config, README, or seed data.
- No code reads or writes any cart, order, product, or session state, because none exists.
- No tests exist, so no suite was run.
- The request fixes the stack: Postgres in docker compose with Alembic, FastAPI/SQLAlchemy/Pydantic/pytest, Next.js App Router/TypeScript/Tailwind/shadcn/Vitest. `.specs/shop-core/request.md:5-8`
- The request fixes the features: catalog (list, search by name, product page), cart (add, change quantity, remove; per guest session in Postgres), checkout (shipping address, total, fake payment that always succeeds), order history per session, and seed data (20 products, 4 categories, stock counts). `request.md:10-15`
- Design rules: only Postgres in Docker, the fake payment is a function, pinned dependency versions, frontend price and cart logic in `frontend/lib/`, one Alembic migration per table change, one task writes the README. `request.md:25-31`

## Why it is so
- The repo is empty because it is a new test fixture for the spec-driven-development plugin. The plugin later explores it and adds features. `request.md:38`
- Out of scope, reserved for later specs: stock reservation, discount codes, admin role, back-in-stock waitlist. `request.md:19-23`. These are probably the planned features for the plugin to add.
- No commit history exists, so there are no commit hashes: unknown.

## What the change can touch
- New: `backend/`, `frontend/`, `frontend/lib/`, docker compose file, Alembic migrations, README. All are absent today.
- Existing: `.specs/shop-core/` only. The session writes no code (`request.md:38`).

## Not answered by the code
- How is the guest session identified (cookie name, header, or token)? How long does it last? Where is it created, backend or frontend?
- Does checkout decrement stock? Reservation is out of scope. What happens when stock is 0 or the quantity exceeds stock at add-to-cart or checkout?
- Are prices stored as integer cents or as numeric? Which currency? Are there tax or shipping fees in the order total?
- Is the catalog list paginated? Is category filtering needed? The request lists only search by name.
- Which dependency versions should be pinned (Python, Node, Postgres image, FastAPI, Next.js)?
- Does the frontend call the backend directly (CORS) or through the Next.js proxy? What are the ports?
- Which fields does the shipping address have, and what validation applies?
- How does the seed run (script, CLI, or migration)? Is it idempotent?
- Is the backend test database a separate Postgres database, or does it use transaction rollback?

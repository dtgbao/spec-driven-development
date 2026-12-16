Target folder: ~/Documents/code/shop-fixture-2. Create it, and run `git init`.

Start a spec with `/spec-driven-development:spec-flow new shop-core`. Use the requirements-first workflow.

The stack:
- Database: PostgreSQL in Docker (docker compose), with Alembic migrations
- Backend: FastAPI, SQLAlchemy, Pydantic, pytest
- Frontend: Next.js (App Router, TypeScript), Tailwind CSS, shadcn/ui, Vitest

These features, and no others:
1. Product catalog: list, search by name, product page.
2. Cart: add, change quantity, remove. Kept per guest session in Postgres.
3. Checkout: shipping address, order total, a fake payment step that always succeeds.
4. Order history for the session.
5. Seed data: 20 products in 4 categories, with stock counts.

Answer the interview from this prompt. Ask me only what this prompt does not answer.

Out of scope. These are reserved for later specs:
- Stock reservation during checkout.
- Discount codes.
- Admin role and product management.
- Back-in-stock waitlist.

Design rules:
- No external service. Docker runs only Postgres. The fake payment is a function.
- Pin each dependency version.
- Keep the price and cart logic of the frontend in `frontend/lib/`, so that Vitest tests it with no browser.
- Test commands: `cd backend && pytest` and `cd frontend && npx vitest run`.
- One Alembic migration for each table change.
- One task writes the README: start Postgres, migrate, seed, start both servers, run the tests.

Stop rules:
- Use only the spec-driven-development plugin. Do not use the `sdd` plugin.
- At each gate, stop and wait for my answer.
- After I approve tasks.md, stop. Do not run `/spec-flow run`.

Context: This app is a test fixture for the spec-driven-development plugin. Later, the plugin explores it and adds features. The app must be small enough to read, and realistic. First I review the specs. This session writes no code.

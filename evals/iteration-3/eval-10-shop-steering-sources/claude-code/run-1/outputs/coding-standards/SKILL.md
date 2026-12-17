---
name: coding-standards
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standards

## When to Apply

Use these rules when you:
- Add or change an API endpoint, a schema or an error response in `backend/`
- Change a model, a constraint, a query or an Alembic migration
- Change cart, checkout or stock logic
- Add or change a page, a component or a form in `frontend/`
- Show, parse or add up money
- Write or change a test in `backend/tests/` or `frontend/tests/`
- Add a dependency, a Docker image or an environment variable
- Review or plan a change of this repository

## How to Use

Read the reference of each topic that your task touches, for example:

```
references/backend/code-conventions.md
references/frontend/code-conventions.md
references/api-standards.md
```

Each reference contains:
- An `Applies to` line with the files and the tasks of the topic
- An index table with the ID, the impact and the text of each rule
- One section for each rule: what goes wrong, an incorrect example and a correct example
- A `## Reference` list of the official docs pages, if a rule uses one

## Topics

| Priority | Topic | Impact | Prefix | Reference |
|---|---|---|---|---|
| 1 | Code conventions | CRITICAL | `be-code-`, `fe-code-` | [backend](references/backend/code-conventions.md), [frontend](references/frontend/code-conventions.md) |
| 2 | API standards | CRITICAL | `api-` | [api-standards](references/api-standards.md) |
| 3 | Data access | CRITICAL | `data-` | [data-access](references/data-access.md) |
| 4 | Rendering | CRITICAL | `render-` | [rendering](references/rendering.md) |
| 5 | Security policies | CRITICAL | `sec-` | [security-policies](references/security-policies.md) |
| 6 | Error handling | HIGH | `be-err-`, `fe-err-` | [backend](references/backend/error-handling.md), [frontend](references/frontend/error-handling.md) |
| 7 | Components | HIGH | `comp-` | [components](references/components.md) |
| 8 | Configuration | HIGH | `be-config-`, `fe-config-` | [backend](references/backend/configuration.md), [frontend](references/frontend/configuration.md) |
| 9 | Dependencies | HIGH | `dep-` | [dependencies](references/dependencies.md) |
| 10 | Forms validation | HIGH | `form-` | [forms-validation](references/forms-validation.md) |
| 11 | State management | HIGH | `state-` | [state-management](references/state-management.md) |
| 12 | Styling | HIGH | `style-` | [styling](references/styling.md) |
| 13 | Testing standards | HIGH | `be-test-`, `fe-test-` | [backend](references/backend/testing-standards.md), [frontend](references/frontend/testing-standards.md) |

## Quick Reference

### Code conventions (CRITICAL)

#### Backend (HIGH)

Applies to: `backend/app/**/*.py`

- `be-code-router-per-resource` - Put the routes of each resource in one module with its own `router`, and register it in `main.py`
- `be-code-sync-handlers` - Declare route handlers with `def`, not `async def`, while the app uses the sync SQLAlchemy `Session`
- `be-code-module-layout` - Keep ORM models in `models.py`, Pydantic schemas in `schemas.py`, and the engine and `get_db` in `db.py`

#### Frontend (CRITICAL)

Applies to: `frontend/app/**/*.tsx`, `frontend/components/**/*.tsx`, `frontend/lib/**/*.ts`

- `fe-code-money-cents` - Parse each money string to integer cents with `toCents`, add up cents, and format with `formatUsd`
- `fe-code-money-owner` - Compute line subtotals and the cart total in the frontend, and show the order total that the backend sent
- `fe-code-logic-in-lib` - Put price, cart, address and API logic in `frontend/lib/`, and import it from components
- `fe-code-alias-imports` - Import project modules with the `@/` alias, never with `../` paths
- `fe-code-file-names` - Name component files in PascalCase, shadcn files in lowercase, and `lib/` files in lowercase

### API standards (CRITICAL)

Applies to: `backend/app/**/*.py`

- `api-money-string` - Send money as a decimal string with two places through the `Money` type, never as a float
- `api-response-model` - Declare `response_model=` with a Pydantic `*Out` schema on each route, and build the schema explicitly
- `api-validate-in-schema` - Put input limits in the Pydantic schema, so bad input gets a 422 before the route runs
- `api-error-detail-text` - Raise `HTTPException(status, "<what>: <detail>")` with 404 for a missing row, 409 for a conflict and 402 for a refused payment
- `api-session-dependency` - Read the guest through `Depends(guest_session)`, and never read the cookie in a route
- `api-mutation-returns-state` - Return the full updated `CartOut` from each cart mutation
- `api-depends-default-form` - Declare a dependency in the default-value form `db: Session = Depends(get_db)`

### Data access (CRITICAL)

Applies to: `backend/app/**/*.py`, `backend/alembic/versions/*.py`

- `data-money-numeric` - Store money as `Numeric(10, 2)` and compute with `Decimal`, never with a float
- `data-conditional-stock-update` - Lower stock with one `UPDATE ... WHERE stock >= quantity`, and refuse the line when no row matched
- `data-statements-2-0` - Query with `select()`, `update()` and `delete()` through `db.execute()` or `db.scalars()`, never `db.query()`
- `data-check-constraints` - Back each business limit with a `CheckConstraint` in the model and in its migration
- `data-lock-session-row` - Lock the guest session row with `with_for_update()` at the start of checkout
- `data-session-per-request` - Get the `Session` from `Depends(get_db)`, and never open `SessionLocal()` in a route
- `data-migration-per-table` - Add one numbered Alembic migration for each table change, with `upgrade()` and `downgrade()`
- `data-price-snapshot` - Copy the unit price into the order line when the order is made
- `data-mapped-columns` - Declare model columns with `Mapped[...]` and `mapped_column()`, not `Column()`
- `data-idempotent-seed` - Insert seed rows with `ON CONFLICT DO NOTHING`, so the seed can run twice

### Rendering (CRITICAL)

Applies to: `frontend/app/**/*.tsx`, `frontend/lib/api.ts`

- `render-await-params` - Type `params` and `searchParams` as a `Promise` and `await` them in an async page
- `render-server-by-default` - Keep a page a server component, and add `"use client"` only to a file that needs state, effects or event handlers
- `render-not-found` - Return `null` from the fetch helper for a missing resource, and call `notFound()` in the page
- `render-search-get-form` - Make search a plain GET form that the server page reads from `searchParams`

### Security policies (CRITICAL)

Applies to: `backend/app/session.py`, `backend/app/catalog.py`, `backend/app/cart.py`, `backend/app/orders.py`

- `sec-guest-session-cookie` - Make a guest session ID with `secrets.token_urlsafe(32)`, and send it in an HttpOnly, SameSite=Lax cookie with no Max-Age
- `sec-scope-by-session` - Filter each cart and order query by the guest session ID, and never take that ID from the request
- `sec-escape-like` - Escape `%`, `_` and `\` in a search term, and pass `escape="\\"` to `ilike`

### Error handling (HIGH)

#### Backend (HIGH)

Applies to: `backend/app/**/*.py`

- `be-err-missing-row` - Return 404 with "<thing> not found: <id>" when a route reads a row by ID and finds none
- `be-err-rollback-before-raise` - Call `db.rollback()` before you raise a refusal after a write in the same request

#### Frontend (HIGH)

Applies to: `frontend/app/**/*.tsx`, `frontend/components/**/*.tsx`, `frontend/lib/api.ts`

- `fe-err-api-error-instanceof` - Catch `ApiError` with `instanceof`, show its message, and rethrow every other error
- `fe-err-detail-list` - Show a string `detail` as it is, and join the `msg` of each item when `detail` is a list

### Components (HIGH)

Applies to: `frontend/components/**/*.tsx`, `frontend/app/**/*.tsx`

- `comp-page-passes-props` - Fetch data in the page, and pass it as props to one component in `components/`
- `comp-ui-primitives` - Build buttons, inputs and cards from `@/components/ui/*`, and merge class names with `cn()`
- `comp-empty-state` - Start a list component with an early return for the empty list, with its fixed text

### Configuration (HIGH)

#### Backend (HIGH)

Applies to: `backend/app/db.py`, `backend/alembic/env.py`

- `be-config-env-with-local-default` - Read each setting from an environment variable, with a local development default
- `be-config-one-default-url` - Import `DEFAULT_URL` from `app.db`, and never copy the database URL

#### Frontend (HIGH)

Applies to: `frontend/next.config.ts`, `frontend/lib/api.ts`

- `fe-config-same-origin-proxy` - Let the browser reach the backend only through the `/api/*` rewrite of Next.js, and add no CORS
- `fe-config-env-with-local-default` - Read the backend address from `BACKEND_URL`, with `http://localhost:8000` as the local default
- `fe-config-backend-url-server-only` - Read `BACKEND_URL` only in server code, and let the browser use `/api`

### Dependencies (HIGH)

Applies to: `backend/requirements.txt`, `frontend/package.json`, `docker-compose.yml`

- `dep-exact-pins` - Pin each package to an exact version: `==` in `requirements.txt`, no `^` or `~` in `package.json`
- `dep-image-tag-exact` - Pin a Docker image to a full version tag, never `latest`

### Forms validation (HIGH)

Applies to: `frontend/components/CheckoutForm.tsx`, `frontend/lib/address.ts`, `frontend/app/checkout/page.tsx`

- `form-validate-in-lib` - Check the fields with a pure `lib/` function, set `noValidate`, and submit only when no field has an error
- `form-same-rules-both-sides` - Treat a field that is blank after trimming as invalid in the frontend check and in the backend schema
- `form-label-for-id` - Pair each `label` `htmlFor` with an input of the same `id`
- `form-error-placement` - Show a field error below its field, and the backend `detail` above the form

### State management (HIGH)

Applies to: `frontend/app/**/*.tsx`, `frontend/lib/api.ts`

- `state-session-data-in-client` - Fetch the cart and the orders in client components through `/api`, and fetch the catalog in server components
- `state-use-api-helper` - Call the backend only through `api()` in `lib/api.ts`
- `state-replace-from-response` - After a cart change, replace the state with the `Cart` that the backend returned

### Styling (HIGH)

Applies to: `frontend/app/globals.css`, `frontend/postcss.config.mjs`, `frontend/app/**/*.tsx`, `frontend/components/**/*.tsx`

- `style-tailwind-v4-import` - Import Tailwind with `@import "tailwindcss";` in `globals.css`, load it through `@tailwindcss/postcss`, and add no `tailwind.config.js`
- `style-utility-classes` - Style with Tailwind utility classes in `className`, and add no CSS module and no inline `style`
- `style-page-shell` - Wrap each page in `main` with `mx-auto max-w-3xl p-6`, and a `h1` with `text-2xl font-semibold`
- `style-error-text` - Show an error in `<p className="text-red-600">`, and add `text-sm` for a field error

### Testing standards (HIGH)

#### Backend (HIGH)

Applies to: `backend/tests/**/*.py`

- `be-test-real-postgres` - Run backend tests on the real Postgres database `shop_test`, never on SQLite or a mock
- `be-test-migrate-and-truncate` - Migrate with Alembic once per session, and truncate every table before each test
- `be-test-client-per-session` - Use one `TestClient` for each guest session, because each client has its own cookie jar
- `be-test-shared-fixtures` - Take the client, the catalog and address Ada from the fixtures of `conftest.py`
- `be-test-case-id` - Start the name of a test that covers a spec case with `test_tc<N>_`, then the behavior
- `be-test-readme-commands` - Change `README.md` and `COMMANDS` in `test_readme.py` in the same change

#### Frontend (HIGH)

Applies to: `frontend/tests/**/*.ts`, `frontend/tests/**/*.tsx`

- `fe-test-component-in-jsdom` - Test one component at a time in jsdom with Testing Library, and pass its data as props
- `fe-test-query-by-role` - Query by role or label first, then by text, and never by CSS class
- `fe-test-shared-fixtures` - Import the products and address Ada from `tests/fixtures.ts`
- `fe-test-case-id` - Start the title of a test that covers a spec case with `TC-<N>:`

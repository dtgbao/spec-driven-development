---
name: coding-standard
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standard

This skill holds the rules that the code and its configs do not show. The configs stay the source of truth for what they hold: `backend/pyproject.toml` (pinned dependencies, the `test` extra) and `frontend/package.json` (pinned dependencies, the `test` script). The project has no code yet, so each rule comes from the official docs of the pinned version and a decision of the team, not from existing code.

## Product

Bookings: guests book a table at one restaurant, and the staff see the bookings of each day. The business rule that shapes the code most, the prevention of a double booking, is not decided (see Open).

## Stack

| Area | Use | Docs | Why |
|---|---|---|---|
| API | FastAPI 0.115.12 | https://fastapi.tiangolo.com/ | |
| Models | Pydantic 2.11.3 | https://pydantic.dev/docs/validation/2.11/ | |
| Data | SQLAlchemy 2.0.40, psycopg 3.2.6, Postgres | https://docs.sqlalchemy.org/en/20/ | |
| Migrations | Alembic 1.15.2 | https://alembic.sqlalchemy.org/en/latest/ | |
| Web | Next.js 15.3.1, App Router | https://nextjs.org/docs/15 | |
| UI | React 19.1.0 | https://react.dev/ | |
| Styling | Tailwind CSS 4.1.4 | https://tailwindcss.com/docs | |
| Language | TypeScript 5.8.3 | https://www.typescriptlang.org/docs/ | |
| Frontend tests | Vitest 3.1.2, Testing Library (React 16.3.0) | https://v3.vitest.dev/ | |
| Backend tests | pytest 8.3.5, httpx 0.28.1 | https://docs.pytest.org/en/8.3.x/ | |

For a framework API that no rule covers, read the Docs page of its version first. Name the URL in your report.

Some docs have no page for the pinned version. FastAPI and Tailwind have no version selector (the Tailwind pages are marked v4.3), and the Alembic pages for 1.15 returned 404, so the latest pages are the link. Check the changelog before you use an option that is newer than the pinned version.

## Structure

```
backend/    FastAPI, SQLAlchemy and Postgres. Not started.
frontend/   Next.js App Router and Tailwind CSS. Not started.
```

The folder layout inside each of them is not decided (see Open).

## Topics

Read each reference whose row matches your task. Read it before you write code. Each rule has an ID. Cite the ID when you apply a rule or when you find a break.

| Topic | Read when you touch | Or when you | File |
|---|---|---|---|
| API standards | `backend/**/routers/**`, `backend/**/main.py` | add or change a route, a request model or a response model | references/api-standards.md |
| Data access | `backend/**/models*.py`, `backend/**/migrations/**` | change a table, a query, the session or a migration | references/data-access.md |
| Configuration | `backend/**/config*.py`, `frontend/.env*` | add a setting or an environment variable | references/configuration.md |
| Components | `frontend/app/**/*.tsx` | write or change a React component | references/components.md |
| State management | `frontend/app/**/*.tsx` | add state, or fetch data in a component | references/state-management.md |
| Rendering | `frontend/app/**/page.tsx`, `frontend/app/**/loading.tsx` | fetch data in a page, or set a cache | references/rendering.md |
| Routing | `frontend/app/**/page.tsx`, `frontend/middleware.ts` | add a route, a link or a middleware | references/routing.md |
| Forms and validation | `frontend/app/**/actions.ts` | write a form or a Server Action | references/forms-validation.md |
| Testing standards | `frontend/**/*.test.tsx`, `backend/tests/**` | write or run a test | references/testing-standards.md |
| Security policies | `frontend/middleware.ts`, `frontend/app/**/actions.ts` | touch login, a session, a cookie, a Server Action or a secret | references/security-policies.md |
| Error handling | `frontend/app/**/error.tsx`, `frontend/app/**/not-found.tsx` | raise or show an error | references/error-handling.md |
| Dependencies | `backend/pyproject.toml`, `frontend/package.json` | add or update a package | references/dependencies.md |

## Open

The team did not decide these items. Ask the user before you choose.

- Double booking: a unique constraint, a capacity for each time slot, or a lock. The code has no schema yet.
- Authentication of the staff: a session cookie (the Next.js docs) or a token from FastAPI. No auth package is in the manifests.
- The call from the frontend to the API: Server Components that call FastAPI, or Route Handlers that proxy it. The decision sets the CORS rules and the place of the API base URL.
- Sync or async SQLAlchemy engine. The manifests support both.
- Folder layout: the package layout of `backend/`, the `src/` folder in `frontend/`, and the folder of the components.
- Lock files: none exist. The manifests pin the direct dependencies only.
- Topics that were not kept, so no rule covers them: code conventions (no formatter or linter config, so no rule), styling (Tailwind v4 changed its directives and class names, read the upgrade guide at https://tailwindcss.com/docs/upgrade-guide before you write CSS), accessibility, i18n, git workflow, deployment, observability and background jobs.

Generated by spec-steering from commit 47eb875.

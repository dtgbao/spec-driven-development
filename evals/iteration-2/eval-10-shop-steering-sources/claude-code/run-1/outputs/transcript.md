# Transcript: eval-10-shop-steering-sources

## Turn 1

**User:** /spec-steering new

*Main agent context: 44,676 tokens. Subagents: none.*

## Project

| Type | Signal | Version | Path |
|---|---|---|---|
| web | Next.js | 15.3.1 | `frontend/package.json` |
| frontend | React | 19.1.0 | `frontend/package.json` |
| backend | FastAPI | 0.115.12 | `backend/requirements.txt` |

The lock files give exact versions, so none of them is a range or a `?`. The other versions are TypeScript 5.8.3, Tailwind 4.1.4, Vitest 3.1.2, Playwright 1.52.0, SQLAlchemy 2.0.40, Pydantic 2.11.3, Alembic 1.15.2 and pytest 8.3.5.

No coding-standard skill exists yet, so this is a fresh run.

Other facts that shape the topics:
- `git log` is empty because there are no commits yet. The code has no commit history or review history to use as evidence.
- The only config files are `frontend/tsconfig.json` and `docker-compose.yml`. There is no linter or formatter config, no CI, no `CONTRIBUTING.md` and no `.env.example`.
- There are specs in `.specs/shop-core/`, plus a `README.md`. I'll read them as written guidance.

## Proposed topics

| Type | Topics |
|---|---|
| all | code-conventions, testing-standards, security-policies, error-handling, dependencies, git-workflow, deployment-workflow |
| backend | api-standards, data-access, background-jobs, configuration, observability |
| frontend | components, state-management, styling, accessibility, forms-validation, i18n, frontend-performance |
| web | rendering, routing, seo |

Q: Which topics do you keep? You can also add a topic that `topics.md` does not list.
GUESS: Keep these 11 topics: code-conventions, testing-standards, error-handling, api-standards, data-access, configuration, components, state-management, forms-validation, rendering and routing. They match code that already exists: the `backend/app` modules, the Alembic migrations, the 10 backend and 10 frontend test files, `CheckoutForm`, and the Next.js `app/` routes. I would skip these topics:
- background-jobs, i18n and seo have no code.
- git-workflow and dependencies have no history or config to draw on.
- security-policies and deployment-workflow are thin: only `payment.py`, `session.py` and `docker-compose.yml`.
- observability, accessibility, styling and frontend-performance have no config or code that sets a rule.

I'd rather decide those after reading the code. A topic with no rule gets no file in any case.

## Turn 2

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 117,534 tokens. Subagents: web-fetch, web-fetch, web-fetch, web-fetch.*

The docs check is done for every rule that uses a framework API. Nothing in the code is deprecated, but the code differs from the docs' preferred form in a few places. I'll ask about each one separately, starting with the one that affects every new route.

CONFLICT: Every backend route and `guest_session` declare the session as a default value: `db: Session = Depends(get_db)` (`backend/app/cart.py:27`, `backend/app/session.py:10` and 14 more places). The FastAPI docs show both forms and tip "Prefer to use the `Annotated` version if possible". They say `Annotated` has been recommended since 0.95.0 and do not deprecate the default-value form: https://fastapi.tiangolo.com/tutorial/dependencies/

Q: Which form is the standard for new routes: `db: Session = Depends(get_db)` as today, or `db: Annotated[Session, Depends(get_db)]`?

GUESS: Keep `db: Session = Depends(get_db)`. All 16 declarations use it, FastAPI 0.115.12 supports it and the docs do not deprecate it. A mix of two forms in one `app/` folder is worse than the docs' preference. I would record `Annotated` as the form to use in a later, repo-wide change.

## Turn 3

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 118,536 tokens. Subagents: none.*

Recorded: `db: Session = Depends(get_db)` is the standard. The evidence is "user, 2026-12-16" plus the FastAPI dependencies docs URL. The `Annotated` form goes to `## Open` as a possible later repo-wide change.

The next conflict is inside the backend. The code mixes two query styles in one repository.

CONFLICT: Every query in the backend uses the 2.0 style: `select(...)`, `update(...)` and `db.get(...)`. The one exception is the cart cleanup in `backend/app/checkout.py:56`, which uses the `Query` API: `db.query(CartLine).filter(CartLine.session_id == session_id).delete()`. The SQLAlchemy docs say "The ORM Query object is a legacy construct as of SQLAlchemy 2.0" and point to `select()`. They do not deprecate `Query` as a whole: https://docs.sqlalchemy.org/en/20/orm/queryguide/query.html

Q: Which form is the standard for new queries and deletes: the 2.0 style (`db.execute(delete(CartLine).where(...))`), or `db.query(...)` as in `checkout.py:56`?

GUESS: The 2.0 style. `checkout.py:56` is the only `db.query` call in 11 modules, the same file already uses `update()` from `sqlalchemy`, and the docs mark `Query` as legacy. I would record `checkout.py:56` as the old form to migrate and `delete(CartLine).where(...)` as the standard.

## Turn 4

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 119,375 tokens. Subagents: none.*

Recorded: the 2.0 style (`delete(CartLine).where(...)`) is the standard. `checkout.py:56` goes in as the old form. The evidence is "user, 2026-12-16" plus the SQLAlchemy docs URL.

The next conflict is on the frontend, between two ways of handling an API error.

CONFLICT: Two forms of API error handling exist in the pages. `frontend/app/checkout/page.tsx:24-25` and `frontend/components/AddToCartButton.tsx:16-17` catch `e instanceof ApiError` and rethrow any other error. `frontend/app/cart/page.tsx:13` and `:21` skip the check and cast the error: `String((e as { detail?: unknown; message: string }).detail ?? (e as Error).message)`. `frontend/app/orders/page.tsx:12` has no error handling at all. `git log` is empty, so no history shows which form is newer. The `ApiError` class is in `frontend/lib/api.ts:3`. No docs page covers this pattern.

Q: Which form is the standard for handling an `api()` error in a page or component?

GUESS: `instanceof ApiError`, with a rethrow for any other error. The spec says the checkout page shows the backend `detail`, and `ApiError` exists to carry that `detail`. Two of the three call sites use it. A cast hides a real bug, such as a `TypeError`, as a message on screen. I would record `cart/page.tsx` as the old form and `orders/page.tsx` as having no error handling yet.

## Turn 5

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 120,080 tokens. Subagents: none.*

Recorded: `instanceof ApiError` with a rethrow is the standard. `cart/page.tsx` is the old form, and `orders/page.tsx` is listed as having no error handling. The evidence is "user, 2026-12-16".

One question left. It is a conflict between the code and the spec, not the docs.

CONFLICT: The design (`.specs/shop-core/design.md:115`) says `PATCH /cart/lines/{product_id}` can return 404, 409 and 422. The code in `backend/app/cart.py:55-59` does not check for a missing line or product. `db.get(...)` returns `None` and the next line dereferences it (`product.stock`, `line.quantity`). A PATCH for a product that is not in the cart ends in a 500 from an `AttributeError`. The sibling routes `add_line` (`cart.py:34-35`) and `remove_line` (`cart.py:71-72`) both return a 404 with `HTTPException`. No test covers this case, and the tests only patch a line that exists (`backend/tests/test_cart_quantity.py`). The FastAPI docs say to `raise HTTPException` for a client error: https://fastapi.tiangolo.com/tutorial/handling-errors/

Q: Is the standard that a route returns 404 when a looked-up row is missing, and is `cart.py:55-59` the old form that gets that fix?

GUESS: Yes. Every other route does a `None` check and raises `HTTPException(404, "<what> not found: <id>")`, and the design asks for 404 on this route. I would write the rule `err-missing-row-404` with `cart.py:55-59` as the `Incorrect` example. I would also list in the report that this route crashes on a missing line. I will not change application code in this run.

## Turn 6

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 121,962 tokens. Subagents: none.*

The default skill folder is `.claude/skills/coding-standard/`, which doesn't exist yet. Your global gitignore (`/Users/baodang/.gitignore_global:4`) ignores `.claude`. When you move the draft there, commit it with `git add -f` or change that rule. You asked for `coding-standard-draft/` at the repository root, which isn't ignored. Nothing is written yet.

## Files to write

| Action | File |
|---|---|
| CREATE | `coding-standard-draft/SKILL.md` |
| CREATE | `coding-standard-draft/references/code-conventions.md` |
| CREATE | `coding-standard-draft/references/testing-standards.md` |
| CREATE | `coding-standard-draft/references/error-handling.md` |
| CREATE | `coding-standard-draft/references/api-standards.md` |
| CREATE | `coding-standard-draft/references/data-access.md` |
| CREATE | `coding-standard-draft/references/configuration.md` |
| CREATE | `coding-standard-draft/references/components.md` |
| CREATE | `coding-standard-draft/references/state-management.md` |
| CREATE | `coding-standard-draft/references/forms-validation.md` |
| CREATE | `coding-standard-draft/references/rendering.md` |
| CREATE | `coding-standard-draft/references/routing.md` |

After writing, I'll run `steering.py lint coding-standard-draft --root .` and fix what it reports.

## What goes in

- **Sources:** each rule comes from the code, the spec's Key Decisions table or your answers. Rules that use a framework API cite the official docs URL for that version.
- **`## Open` items:**
  - the `Annotated[Session, Depends(...)]` form, for a later repo-wide change;
  - `orders/page.tsx` has no error handling;
  - `orders.py` queries order lines once per order;
  - the spec lists Playwright E2E tests and fast-check property tests, but neither exists yet;
  - there is no logging, linter or CI.
- **Known bug:** `PATCH /cart/lines/{product_id}` returns a 500 instead of a 404 for a missing line (`cart.py:55-59`). It becomes the `Incorrect` example of `err-missing-row-404`, and I will list it in the report. I won't change application code.
- **Dropped rules:** shadcn CLI rules are left out because the shadcn docs page did not confirm where `add` writes files. The Alembic rule cites the `latest` docs page, because the 1.15 URL returned 404.

Q: Do you approve writing these 12 files to `coding-standard-draft/`?

GUESS: Yes. You asked for this folder and for the lint to run there, and you will move it into `.claude/skills/` yourself.

## Turn 7

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 173,765 tokens. Subagents: none.*

I wrote 12 files to `coding-standard-draft/`: `SKILL.md` and 11 topic references, holding 58 rules. The lint reports 0 errors and 1 warning.

The warning is `GENERATED`. The repository has no commit yet, so `git rev-parse --short HEAD` fails and the last line reads `Generated by spec-steering from commit none.` After your first commit, replace `none` with that short hash. `update` reads this line.

## Rules by source

| Topic | Rules | From code | From code and docs | From you (user, 2026-12-16) |
|---|---|---|---|---|
| code-conventions | 6 | 3 | 3 | 0 |
| testing-standards | 9 | 6 | 3 | 0 |
| error-handling | 5 | 0 | 3 | 2 |
| api-standards | 8 | 2 | 6 | 0 |
| data-access | 9 | 1 | 7 | 1 |
| configuration | 3 | 1 | 2 | 0 |
| components | 5 | 3 | 2 | 0 |
| state-management | 4 | 2 | 2 | 0 |
| forms-validation | 3 | 2 | 1 | 0 |
| rendering | 3 | 0 | 3 | 0 |
| routing | 3 | 1 | 2 | 0 |

I did not use any outside skill. Every kept topic had rules from the code and the spec, so I skipped the `skills.sh` search.

## Conflicts you decided

- **`Depends`:** `db: Session = Depends(get_db)` stays the standard. The FastAPI docs prefer `Annotated` but don't deprecate the other form. The `Annotated` form is in `## Open`.
- **Queries:** the 2.0 style, `delete(...)`, is the standard. `checkout.py:56` (`db.query`) is the old form (`data-sqlalchemy-2-style`).
- **Frontend API errors:** `instanceof ApiError` with a rethrow is the standard. `cart/page.tsx` is the old form (`err-api-error-instanceof`).
- **404 for a missing row:** this is the standard (`err-missing-row-404`).

## Things to know

- **Bug, not fixed:** `PATCH /cart/lines/{product_id}` returns a 500 for a line that isn't in the cart (`backend/app/cart.py:55-59`). The design says 404. No test covers it. I changed no application code.
- **Alembic docs:** the 1.15 page returned 404, so I cited the `latest` page, which is 1.20. The FastAPI docs have no version in the URL.
- **Vitest docs:** I cited the v3 page.
- **Dropped rules:** the shadcn docs page did not confirm where `add` writes files, so I left out a CLI rule. `comp-ui-primitives` rests on `components.json` and the code.
- **Other `## Open` items:**
  - `orders/page.tsx` has no error handling.
  - `orders.py` queries order lines once per order.
  - Playwright and fast-check are installed, but no end-to-end or property tests exist.
  - No client data library has been chosen.
  - There is no logging, linting or CI.

## Your next steps

1. Read the files and fix anything that is wrong.
2. Move the folder to `.claude/skills/coding-standard/` and commit it. Your global gitignore (`/Users/baodang/.gitignore_global:4`) ignores `.claude`, so use `git add -f` or change that rule.
3. Start a new Claude Code session so it picks up the skill.

A team should review these rules the way it reviews code.

## Turn 8

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 175,127 tokens. Subagents: none.*

I didn't ask a question in my last message, so there is nothing to answer. The work is finished: `coding-standard-draft/` holds `SKILL.md` and 11 topic references with 58 rules, and the lint reports 0 errors and 1 warning.

The warning stays until the repository has a commit. Once you commit, replace `none` with the short hash in the last line of `SKILL.md`, because `update` reads that line to see what changed.

Still to do on your side:
1. Read the files and fix anything that is wrong.
2. Move the folder to `.claude/skills/coding-standard/`. Your global gitignore ignores `.claude`, so commit it with `git add -f` or change that rule.
3. Start a new Claude Code session so it loads the skill.

I did not touch the application code. The `PATCH /cart/lines/{product_id}` bug at `backend/app/cart.py:55-59` (500 instead of 404) is still there and listed in `## Open`.

## Turn 9

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 175,656 tokens. Subagents: none.*

I asked nothing in my last message, and the work is already finished, so there is nothing to continue.

The draft is in `coding-standard-draft/`: `SKILL.md` and 11 topic references with 58 rules. The lint reports 0 errors and 1 warning. The warning is the missing commit hash on the last line of `SKILL.md`, because the repository has no commit yet.

Next steps for you:
1. Read the files and fix anything that is wrong.
2. Move the folder to `.claude/skills/coding-standard/`.
3. Commit it with `git add -f`, because your global gitignore ignores `.claude`.
4. Replace `none` on the last line of `SKILL.md` with the short commit hash once you have a commit.
5. Start a new Claude Code session so it loads the skill.

I did not change any application code. The `PATCH /cart/lines/{product_id}` bug at `backend/app/cart.py:55-59` is still there (500 instead of 404) and is listed in `## Open`.

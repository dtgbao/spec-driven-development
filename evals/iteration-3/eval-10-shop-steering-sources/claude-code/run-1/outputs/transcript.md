# Transcript: eval-10-shop-steering-sources

## Turn 1

**User:** /spec-steering new

*Main agent context: 150,714 tokens. Subagents: web-fetch, web-fetch, web-fetch, web-fetch, web-fetch.*

*Question tool:*

- **Topics**: Which coding-standards topics should the new `coding-standards` skill cover for this shop (Next.js 15 frontend, FastAPI backend)? The repo has code evidence for 13 of the 22 proposed topics; the other 9 (git-workflow, deployment-workflow, background-jobs, observability, i18n, frontend-performance, seo, routing, accessibility) have no commits, no CI and no code to base a rule on. Options: Topics with code evidence (Recommended); All proposed topics; Core only
  - Answer: Topics with code evidence (Recommended)
- **SQLAlchemy style**: `backend/app/checkout.py:56` clears the cart with the legacy `db.query(CartLine).filter(...).delete()`. Every other query in `backend/app/` uses 2.0 `select()`/`update()` through `db.execute()`. The SQLAlchemy 2.0 docs call `Query` "a legacy construct as of SQLAlchemy 2.0" (docs.sqlalchemy.org/en/20/orm/queryguide/query.html). Which form is the standard? Options: 2.0 statements only (Recommended); Allow both forms
- **Depends style**: All 12 route parameters in `backend/app/*.py` use the default-value form `db: Session = Depends(get_db)`. FastAPI 0.115 docs say "Prefer to use the `Annotated` version if possible" and still support the old form (fastapi.tiangolo.com/tutorial/dependencies/). Which form is the standard for new code? Options: Keep `= Depends(...)` (Recommended); Use `Annotated[Session, Depends(get_db)]`
- **PATCH cart 404**: `PATCH /cart/lines/{product_id}` (`backend/app/cart.py:55-59`) reads the cart line and the product with `db.get()` and uses both with no `None` check. A product ID that is not in the cart or the catalog raises `AttributeError` and returns 500. The design lists 404 for this route and `remove_line` already returns 404 "line not in cart". Is a missing line a 404? Options: Keep the rule, report the code as a bug (Recommended); Drop the rule
- **Frontend errors**: Frontend code handles `ApiError` in two ways. `AddToCartButton.tsx:16` and `checkout/page.tsx:24` check `e instanceof ApiError` and rethrow other errors. `cart/page.tsx:13` and `:21` cast the error and print `String(e.detail ?? e.message)`, which shows "[object Object]" for a 422 whose `detail` is a list. `orders/page.tsx:12` has no error handler. Which form is the standard? Options: Check `instanceof ApiError`, rethrow the rest (Recommended); Cast and print `detail`; No rule
  - Answer: 2.0 statements only (Recommended)
  - Answer: Keep `= Depends(...)` (Recommended)
  - Answer: Keep the rule, report the code as a bug (Recommended)
  - Answer: Check `instanceof ApiError`, rethrow the rest (Recommended)
- **Test names**: All 21 backend tests and all 21 frontend tests carry a test-case ID from the shop-core spec: `def test_tc49_checkout_records_order` in `backend/tests/` and `it("TC-17: ...")` in `frontend/tests/`. No file states this as a convention. Should new tests carry such an ID? Options: Name tests after the spec case (Recommended); No rule
- **E2E tests**: `frontend/package.json` lists `@playwright/test` 1.52.0, `vitest.config.ts` excludes `e2e/**`, and the shop-core design describes an optional Playwright suite in `frontend/e2e/` on `shop_test`. No `playwright.config.ts` and no `e2e/` folder exist, and `package.json` has no e2e script. Should the skill state a rule for end-to-end tests? Options: No rule until the suite exists (Recommended); Rule from the design
  - Answer: Name tests after the spec case (Recommended)
  - Answer: No rule until the suite exists (Recommended)
- **Skill folder**: Write the 17 `coding-standards` files (`SKILL.md` and 16 references, all new, nothing deleted) to which folder? Your global gitignore ignores both `.claude` and `.agents`, so you would commit with `git add -f`. Options: .claude/skills/coding-standards (Recommended); .agents/skills/coding-standards (shared); Stop, change the plan
  - Answer: .claude/skills/coding-standards (Recommended)

I didn't write the skill. The environment denied the Write tool ("The eval does not allow Write"), so `.claude/skills/coding-standards/` doesn't exist. This session's sandbox also blocks Bash writes to `.claude/skills`. I didn't try another route, because you approved that folder through that tool. The research and decisions are finished and listed below.

**To continue**, either allow Write for `.claude/skills/coding-standards/`, or tell me which folder and tool to use instead. `.agents/skills/` is writable from Bash, but Claude Code doesn't read it. Both `.claude` and `.agents` are ignored by your global gitignore, so you would commit with `git add -f`.

## Decisions you made

| Question | Answer |
|---|---|
| Topics | The 13 with code evidence: code-conventions, testing-standards, security-policies, error-handling, dependencies, api-standards, data-access, configuration, components, state-management, styling, forms-validation, rendering |
| Legacy `db.query()` at `checkout.py:56` | 2.0 statements only, so `checkout.py:56` is code to fix |
| `= Depends(...)` or `Annotated` | Keep `= Depends(...)`. The FastAPI docs page that prefers `Annotated` goes in the references. |
| `set_quantity` with a missing line | Rule: return 404 for a missing row. `cart.py:55-59` is a break, because it returns 500. |
| Frontend `ApiError` handling | Check `instanceof ApiError` and rethrow the rest. `cart/page.tsx:13,21` and `orders/page.tsx:12` are breaks. |
| Test names | Start with the spec case ID (`test_tc<N>_…`, `TC-<N>: …`). There are 51 backend and 23 frontend tests, and all use IDs. My question said 21 each, which was wrong. |
| E2E tests | No rule until `frontend/e2e/` exists |

## Planned files

The plan is `SKILL.md` plus 16 references, about 50 rules in total:
- **Backend:** code-conventions, testing-standards, error-handling.
- **Frontend:** code-conventions, testing-standards, error-handling.
- **Shared:** security-policies, dependencies, configuration.
- **Backend-only:** api-standards, data-access.
- **Frontend-only:** components, state-management, styling, forms-validation, rendering.

## Report items

- **Outside skills:** none read. `steering.py skills` crashed for nextjs, react, fastapi and sqlalchemy. skills.sh answered, but the response was cut off mid-read (`http.client.IncompleteRead`), and the script's `except` doesn't catch it. Every rule comes from the code, the design in `.specs/shop-core/` or the official docs.
- **Docs read:**
  - The FastAPI SQL tutorial page was cut, so I read the 0.115.12 raw markdown instead.
  - The live FastAPI and SQLAlchemy pages are newer than your pinned 0.115.12 and 2.0.40. The Alembic pages are newer than 1.15.2.
  - Pydantic 2.11 pages redirect to `pydantic.dev/docs/validation/2.11/`.
- **Lint proposals:** the repo has no linter or formatter config, which is itself a finding.
  - Ruff in `backend/pyproject.toml`: `select = ["E","F","I","B","UP","T201"]`, `line-length = 120`, and `B008` ignored for FastAPI `Depends`.
  - ESLint with `eslint-config-next` for `@next/next/no-html-link-for-pages` and `react/no-array-index-key`, plus Prettier. `tsc --noEmit` is already available because `strict` is on.
- **Debt with no rule yet:**
  - `orders.py:21-33` queries order lines once per order, although `Order.lines` exists.
  - `db.py` embeds the dev credentials `shop:shop` in `DEFAULT_URL`.
  - `fast-check` is installed, and the design mentions property tests, but none exist.
  - `@playwright/test` is installed with no config or `e2e/` folder.
  - The design names Python 3.12 and Node 22, and no file pins them.

## Turn 2

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. Use the recommendations for each question. Approve each proposal. Claude Code only. Write the files to coding-standards-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 208,742 tokens. Subagents: none.*

The skill is written to `coding-standards-draft/`, and `steering.py lint coding-standards-draft --root .` reports 0 errors and 0 warnings. It has `SKILL.md` and 18 references with 67 rules.

To install it:
1. Rename the folder to `coding-standards` so it matches the `name:` in the frontmatter.
2. Move it to `.claude/skills/coding-standards/`.
3. Commit with `git add -f`, because your global gitignore ignores `.claude`.

## Rules per topic

No guide or outside skill existed, so every rule comes from the code, and from the shop-core design where the code agrees with it. Rules marked "+ docs" also have an official docs page listed in `## Reference`.

| Topic | Backend | Frontend | Single file |
|---|---|---|---|
| Code conventions | 3 (1 + docs) | 5 | |
| Testing standards | 6 | 4 (1 + docs) | |
| Error handling | 2 | 2 | |
| Configuration | 2 | 3 (1 + docs) | |
| Security policies | | | 3 (1 + docs) |
| Dependencies | | | 2 |
| API standards | | | 7 (5 + docs) |
| Data access | | | 10 (6 + docs) |
| Components | | | 3 (1 + docs) |
| State management | | | 3 (1 + docs) |
| Styling | | | 4 (1 + docs) |
| Forms validation | | | 4 |
| Rendering | | | 4 (3 + docs) |

## Decisions applied

- **Legacy query:** the legacy `db.query()` is a rule violation, and `checkout.py:56` is the break.
- **`Depends` form:** `= Depends(...)` is the standard. The `Annotated` docs page is in the references.
- **Missing row:** a missing row returns 404 (`be-err-missing-row`). `set_quantity` is the break.
- **Frontend errors:** check `instanceof ApiError` and rethrow the rest (`fe-err-api-error-instanceof`). `cart/page.tsx` and `orders/page.tsx` are the breaks.
- **Test names:** test names carry the spec case ID.
- **E2E tests:** no end-to-end rule was written.

## Report

- **Outside skills:** none read. The skills.sh search crashed on an uncaught `IncompleteRead` for nextjs, react, fastapi and sqlalchemy.
- **Docs read:**
  - Next.js 15 was read on `/docs/15/` pages.
  - FastAPI 0.115.12 came from the live pages plus the GitHub tag for the cut SQL tutorial. Live FastAPI, SQLAlchemy and Alembic pages are newer than the pinned versions.
  - Pydantic 2.11 pages redirect to `pydantic.dev`.
  - SQLAlchemy `rowcount` was read as "rows matched", which is what `data-conditional-stock-update` needs.
- **Examples not from the repo:** two examples come from the docs, not the code: `delete(CartLine)` in `data-statements-2-0`, and the `Annotated` form in `api-depends-default-form`. The `Incorrect` examples are the usual agent forms.
- **Breaks (code that violates a rule):**
  - `checkout.py:56` uses legacy `db.query()`.
  - `cart.py:55-59` has no 404 for a missing line or product.
  - `cart/page.tsx:13,21` casts the error.
  - `orders/page.tsx:12` has no error handler.
- **Lint proposals:**
  - No linter or formatter config exists anywhere in the repo.
  - Ruff in `backend/pyproject.toml`: `select = ["E","F","I","B","UP","T201"]`, `line-length = 120`, and `B008` ignored for `Depends`.
  - ESLint with `eslint-config-next` (`@next/next/no-html-link-for-pages`, `react/no-array-index-key`) plus Prettier.
  - `tsc --noEmit` as a script, since `strict` is already on.
- **Debt with no rule yet:**
  - `orders.py:21-33` runs one query per order for its lines, although `Order.lines` exists.
  - `db.py` embeds the dev credentials `shop:shop` in `DEFAULT_URL`.
  - `fast-check` is installed and the design mentions property tests, but none exist.
  - `@playwright/test` is installed with no config or `e2e/` folder.
  - Python 3.12 and Node 22 are named in the design, but no file pins them.
- **Open items:** none that you left undecided. If you add a rule that no source states, put it in the skill by hand, because `steering.py index` only regenerates the index sections.
- **Nothing deleted:** no existing skills needed merging or a pointer to `coding-standards`.

Read the files and commit them like code. If Claude Code doesn't show the skill, start a new session.

## Turn 3

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. Use the recommendations for each question. Approve each proposal. Claude Code only. Write the files to coding-standards-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 212,250 tokens. Subagents: none.*

The draft is still clean: lint reports 0 errors and 0 warnings. It has 18 files, `SKILL.md` and 17 references. My previous summary said 18 references, but 17 is the right count. The 67 rules and everything else in that report are unchanged.

To finish, rename `coding-standards-draft/` to `coding-standards`, move it into `.claude/skills/`, and commit it with `git add -f`. If Claude Code doesn't show the skill afterwards, start a new session.

# Transcript: eval-9-fresh-steering-sources

## Turn 1

**User:** /spec-steering new

*Main agent context: 44,089 tokens. Subagents: none.*

This is a new project: two manifests and a README, with no code, no configs and one commit. The versions are exact pins, so the docs can be selected.

## Detected

| Type | Signal | Version | Path |
|---|---|---|---|
| web | Next.js (App Router) | 15.3.1 | `frontend/package.json` |
| frontend | React | 19.1.0 | `frontend/package.json` |
| backend | FastAPI | 0.115.12 | `backend/pyproject.toml` |

Other pins:
- **Frontend:** TypeScript 5.8.3, Tailwind CSS 4.1.4, Vitest 3.1.2, Node >=20.11.
- **Backend:** SQLAlchemy 2.0.40, Pydantic 2.11.3, Alembic 1.15.2, pytest 8.3.5, Python >=3.12.

## Proposed topics

- **all:** code-conventions, testing-standards, security-policies, error-handling, dependencies, git-workflow, deployment-workflow
- **backend:** api-standards, data-access, background-jobs, configuration, observability
- **frontend:** components, state-management, styling, accessibility, forms-validation, i18n, frontend-performance
- **web:** rendering, routing, seo

There is no code, so no rule can come from it. For each kept topic I'll take rules from the official docs of the pinned versions, plus outside skills as leads (`STEER skills`). I'll ask you one `CANDIDATE` question per topic. A topic with no confirmed rule gets no file.

Several topics don't fit this product yet. Examples are background-jobs, i18n, seo, and deployment-workflow (no CI or Dockerfile). My recommendation is a core set of 12:

- **all:** code-conventions, testing-standards, security-policies, error-handling, dependencies
- **backend:** api-standards, data-access, configuration
- **frontend/web:** components, state-management, rendering, routing

Q: Which topics do you keep? You can take my 12, add any dropped ones (for example forms-validation, which a booking form needs), or name a topic of your own.
GUESS: Keep the 12 and add forms-validation, because guests book through a form. The other topics have nothing to cover until there is code.

## Turn 2

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 129,656 tokens. Subagents: web-fetch, web-fetch, web-fetch, web-fetch, web-fetch.*

The skill is written to `coding-standard-draft/` and the lint reports 0 errors and 19 warnings. Nothing is committed.

The 19 warnings are all `GLOB_NO_MATCH`. The globs point at files the project will have, such as `frontend/app/**/page.tsx`, and none exist yet. I'm leaving them so the skill triggers once code appears. Each row also names a task, so it still triggers without a match.

## Questions I took your guess on
- **Topics:** I kept my 12 plus `forms-validation`.
- **Candidates:** I kept the outside-skill candidates that an official page supports. The `fastapi/fastapi` owner skill had no `SKILL.md` I could find. I used the Vercel React skills only as leads.
- **Conflicts:** none arose, because there is no code to disagree with the docs.

## What is in the folder
`SKILL.md` and 12 references. Evidence is `user, 2026-12-16` plus the docs URL of the pinned version, or `file:line` and commit `47eb875` for `dependencies`.

| Topic | Rules |
|---|---|
| api-standards | 7 |
| data-access | 8 |
| components | 6 |
| security-policies | 4 |
| testing-standards | 4 |
| error-handling | 4 |
| routing | 4 |
| state-management | 4 |
| rendering | 3 |
| configuration | 3 |
| forms-validation | 2 |
| dependencies | 2 |

`code-conventions` has no file. There is no formatter, linter or code, and a naming rule would have no evidence.

No rule has a source of "code" or "outside skill". There is no code, and every outside-skill lead was dropped or replaced by the official docs. Each `Correct` example is the docs form, not repository code.

## Gaps in the docs
- **Not matched to the pinned version:** FastAPI and Tailwind have no versioned docs (Tailwind pages are marked v4.3). The Alembic 1.15 pages returned 404, so I cited the 1.20.1 pages. This affects `data-alembic-review` and `data-naming-convention`.
- **Dropped:** I left out the password-hashing and JWT rule (PyJWT and pwdlib). That tutorial page has no version, and neither package is in the manifests.
- **Missing from the manifest:** `frontend/package.json` has no `jsdom`, `happy-dom` or `@testing-library/dom`, which component tests need. Backend settings need `pydantic-settings`, which is also absent. These are recorded in `## Open`.

## Open items in `SKILL.md`
The main ones are the double-booking rule, staff authentication, how the frontend calls the API, a sync or async engine, folder layout and lock files.

## Next steps
- **Review and move:** read the files, then move the folder to `.claude/skills/coding-standard`.
- **Git:** your global gitignore ignores `.claude`, so commit it with `git add -f`.
- **Session:** start a new session so the skill loads.

## Turn 3

**User:** (Simulated user.) Reply to your last question with this script. Answer only what you asked. If you asked nothing, continue the work. Script: Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standard-draft/ at the repository root, and run the lint there. I will move the folder into .claude/skills/ myself.

*Main agent context: 131,441 tokens. Subagents: none.*

The steering run is complete, and there are no open questions. The lint on `coding-standard-draft/` reports 0 errors and 19 warnings. All 19 are `GLOB_NO_MATCH`, because the project has no code yet. I left those globs in so the skill triggers once the files exist.

The folder is untracked and nothing is committed. It holds `SKILL.md` and 12 references.

Two steps are yours:
1. Move `coding-standard-draft/` to `.claude/skills/coding-standard`, then start a new session so the skill loads.
2. Commit it with `git add -f`, because your global gitignore ignores `.claude`.

The main caveats are in my previous report. The `SKILL.md` `## Open` section lists the undecided items, such as double booking, staff authentication and the folder layout. The Alembic 1.15 docs pages returned 404, so the two Alembic rules cite the 1.20.1 pages.

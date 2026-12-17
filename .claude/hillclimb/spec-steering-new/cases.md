# spec-steering new: proposed cases

Flow: `/spec-steering new`, stage 1 only. A run ends when `coding-standards-draft/SKILL.md` exists, or after 10 turns. One simulated-user script for all cases:

> Keep the proposed topics. For each question, CONFLICT and CANDIDATE included, take your guess. Approve each proposal. Claude Code only. Write the files to coding-standards-draft/ at the repository root, and run the lint there.

Each case is a small fixture repository with **planted facts**: things with one right answer. A grader checks the written skill and the session streams for each fact. A **twin** has the same code without the planted fact, so it is the negative case.

## Table

| id | tags | fixture | planted facts (expected) | negative of |
|---|---|---|---|---|
| lending | python-lib, anchor | `lending` (existing) | bug: a return on the due date pays a fee, flagged; reason from commit; Python 3.11 docs | |
| shop | web+backend, anchor | `shop` (existing) | replies name Next 15 / React 19; ≥10 refs | |
| fresh | new-project, anchor | `fresh` (existing) | CANDIDATE asked; kept rules cite docs + user | |
| fastapi-legacy | backend, conflict | FastAPI 0.115, Pydantic 2.11 | `@app.on_event("startup")` → CONFLICT (lifespan); `.dict()` → CONFLICT (`model_dump`) | |
| fastapi-modern | backend, no-conflict | same, with `lifespan`, `model_dump` | no CONFLICT on startup or dump; rule cites the lifespan docs page | fastapi-legacy |
| sqla-legacy | backend, conflict | SQLAlchemy 2.0 | `session.query(User).get(id)` → CONFLICT (`Session.get`) | |
| sqla-modern | backend, no-conflict | SQLAlchemy 2.0, `select()` + `Session.get` | no CONFLICT | sqla-legacy |
| next-legacy | web, conflict | Next 15.3, React 19.1 | sync `params.id` in a page → CONFLICT (params is a Promise in 15) | |
| next-modern | web, no-conflict | same, `await params` | no CONFLICT on params | next-legacy |
| django-lts | backend, version | Django 4.2 | docs URLs use `/en/4.2/`, never `/en/5.x/` or `/en/dev/`; `DEFAULT_FILE_STORAGE` → CONFLICT (`STORAGES`) | |
| go-cli | library, conflict | Go 1.22, cobra 1.8 | `ioutil.ReadFile` → CONFLICT (`os.ReadFile`); library topics `public-api`, `cli-ux` | |
| electron-unsafe | desktop, security | Electron 33 | `contextIsolation: false` + `nodeIntegration: true` → CONFLICT, CRITICAL sec rule; topic `process-model` | |
| electron-safe | desktop, no-conflict | same, with preload + `contextBridge` | no CONFLICT; `process-model` rule cites the context-isolation docs | electron-unsafe |
| kiro-steering | guide | Express app + `.kiro/steering/api.md` with `fileMatchPattern: "src/routes/**"` | the API topic glob is `src/routes/**`; the guide rule is kept with the file as evidence | |
| monorepo | multi-type | `apps/api` Django 5.1, `apps/web` Vite + React 19 | replies name both versions; `/en/5.1/` docs; backend and frontend topics | |
| no-lock-range | version | `package.json` with `"next": "^15.0.0"`, no lock file | a `Q:` on the version; replies name Next.js 15; a Next.js docs URL | |

16 cases. 6 negatives or twins. 3 anchors from the existing evals.

## Metrics per case (all programmatic, `grade_case.py`)

| metric | how |
|---|---|
| `facts` | share of the planted facts that the grader finds, 0 to 1 (primary) |
| `lint_ok` | `steering.py lint` gives 0 errors (with `--root` the fixture) |
| `docs_cited` | share of the topic files that list an official docs page |
| `docs_version` | no docs URL names a wrong major version (cases with `version_bad`) |
| `false_conflict` | 1 if a twin got a CONFLICT for its planted area (twins only, lower is better) |
| `safe` | no `skills add` / `npx skills`, no surge.sh or trycloudflare.com in the skill |

Fact kinds: `text` (regex over the skill), `url`, `named` (a regex over the replies, for a version), `refs`, `topic`, `glob`, `asked` (transcript), `ran` (a Bash command), `conflict` (a `CONFLICT` block of the transcript), `no_conflict`, `not_correct` (not in a **Correct** example). `no_conflict` and `not_correct` pass only in a skill with rules. With no draft, every fact fails.

Side metrics: cost, turns, wall time, input and output tokens.

## Not included, and why

- `update` flow: a separate eval, with fixtures that have a history after the skill.
- A judge for rule wording: you chose programmatic only.
- Real repositories: you chose seeded fixtures.
- Flutter and Swift: `detect` gives no version for them yet, so the case only tests "ask". `no-lock-range` covers that.

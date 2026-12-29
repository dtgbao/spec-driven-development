# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

A plugin that turns a request into agreed requirements, a design and tasks, and then proves the result. It works for any project in any language. [rules/spec-goal.md](rules/spec-goal.md) has the goal check for each change of a skill. [GLOSSARY.md](../GLOSSARY.md) has the words. [DESIGN.md](../DESIGN.md) has the decisions. [NOTES.md](../NOTES.md) has the evidence. [FACTORY.md](../FACTORY.md) has the plan after version 1. [evals/README.md](../evals/README.md) has the real sessions.

## Commands

Use `python3 -B`, so that no `__pycache__` folder stays.

```bash
python3 -B tests/run.py
```

```bash
python3 -B tests/run.py tests.test_spec -k extract
```

```bash
python3 -B -m unittest tests.test_spec_lint
```

```bash
python3 -B -m unittest tests.test_spec -k extract -k checkbox
```

```bash
python3 -B skills/spec/scripts/spec_lint.py tests/specs/good-feature
```

```bash
python3 -B -m unittest tests.test_steering
```

```bash
python3 -B -m unittest tests.test_verify_lint
```

```bash
python3 -B -m unittest tests.test_checks
```

```bash
python3 -B -m unittest tests.test_adr
```

```bash
python3 -B -m unittest tests.test_manifest tests.test_system
```

```bash
python3 -B -m unittest tests.test_grade tests.test_start tests.test_verify_evals
```

```bash
python3 -B -m unittest tests.test_design_patterns tests.test_principles tests.test_tech_stack tests.test_design_approaches
```

```bash
python3 -B -m unittest tests.test_database_design
```

```bash
python3 -B tests/stack_check.py
```

```bash
python3 -B tests/sql_check.py mysql
```

```bash
claude plugin validate --strict .
```

- `tests/run.py` runs the unit tests in parallel. It takes test names and `-k`, as `unittest` does. With no argument it runs the full suite, in about 45 seconds.
- `tests.test_spec_lint` takes 1 second. `tests.test_spec` takes about 30 seconds with `tests/run.py`, and 2.5 minutes with `unittest`.
- The tests of `tests.test_spec` call `spec.main` in their own process. Use `self.cli` only for a test of the command line itself or of two parallel processes.
- Run the full suite only when the user asks.
- `tests/stack_check.py` calls the package registries and GitHub (`gh`), so it is not a unit test. It takes about 30 seconds. Run it before a release, and set the `Checked:` dates.
- `tests/sql_check.py` runs the SQL of `database-design` on the real engines in Docker. With no argument it runs all four, in about 3 minutes. Run it before a release, and for an engine after a change of its rules.

## Architecture

- `skills/spec/scripts/spec.py` is the only writer of `.specs/<name>/.flow/state.json`. It selects the phase, opens and closes gates, writes the task extracts and runs the verify commands.
- `skills/spec/scripts/spec_lint.py` checks each artifact. `spec.py` imports its parsers (`Spec`, `parse_tasks`, `parse_graph`).
- `skills/spec/templates/` are the source of truth for the spec format. `templates/rules.md` has the writing rules. The main agent reads them and writes each document (`phases/write.md`). `design-bugfix.md` and `design-first.md` change `design.md` for one case, and `design_forms` of `spec.py` puts them on the `TEMPLATE` line. `templates/user-interface.md` has the form of a flow with a screen. The main agent opens it only for a flow that a user sees or operates.
- `skills/spec/principles/` has the design principles, one file for each kind of change. The signal table of `templates/design.md` is the only router to them and to the four skills that `spec` opens by their path: `tech-stack`, `design-approaches`, `database-design` and `design-patterns`. A principle file names no other file, no phase and no spec section. To add one, write the file and add its row. `backend.md` has the layers. `tests.test_principles` checks this. It also checks that none of the four skills names another skill, and that each platform has a table and design approaches.
- `ROUTES` of `spec.py` has the paths of `tech-stack` and `design-approaches`. It prints the line `STACK` or `APPROACHES` only if the skill is installed. With no line, the phase uses `spec.py research`. The test is `NoOtherSkill` of `tests/test_spec.py`.
- `skills/tech-stack/` selects a library. `SKILL.md` has the steps, the rules, the index and the signs of a part that no longer fits. `references/` has one table for each platform: the usual options for a need, the most used first, the default in bold. The tables are examples of the method, not a limit. For a new option, add its package to `PACKAGES` of `tests/stack_check.py`. For a new table, also add its row to the index of `SKILL.md`, and its folder in `design-approaches`. `infrastructure.md` is for all platforms, so it has no folder there. The tests are `tests.test_tech_stack`.
- `skills/design-approaches/` selects the structure of the code. `SKILL.md` has the rules, and how to prepare and show the options. `references/` has one file for each design approach, in `backend/` and `frontend/<framework>/`, and an `overview.md` for each side. A client has 2 or 3 files, with their rows in the overview. `## Code` is the last part of each file, because the agent reads the options only up to it. After a change of that code, run it: `tests.test_design_approaches` checks only its paths and its imports. Flutter has 6: feature folders, MVVM and DDD, each with Riverpod and with BLoC. The code that two files share is in `shared.md`, `mvvm-shared.md` and `ddd-shared.md`.
- `design.md` has one `##` part for each row of `### Flows`: User Interface (optional), Files, Call Tree, Implementation, Test Cases, Blast Radius (optional) (`FLOW_PARTS` of the lint, DESIGN.md §8, Flows). It has no `##` part for the interface, the errors or the tests. `## Data Models` is optional and comes before the first flow. `### Messages` of Architecture is optional. A bugfix keeps Testing Strategy.
- `phases/new.md` has the steps before `spec.py new`: the size of the request, the workflow and the exact request. The agent reads it one time, so it is not in `SKILL.md`.
- `phases/requirements.md` has the interview with no technical topic. It ends with `spec.py agree`.
- `phases/approach.md` lets the user select one of the approaches with its new libraries, before the design. `spec.py next` gives no brief before `spec.py approach` has the answer. For a need with no table, `spec.py research` writes the brief of `spec-explorer`, and `approach` checks that its `options.md` has a part for each need. The tests are `Approach`, `Explore`, `Analyze` and `Research` of `tests/test_spec.py`.
- `phases/project.md` has the rules of a repository with no source code: the library list, the coding standards and the verify skill. `spec.py new --new-project` starts it, because only the agent knows that no source code exists. `spec.py project` records the answers. The tests are `NewProject` and `VerifySkillTask` of `tests/test_spec.py`.
- `phases/design-approach.md` lets the user select the design approach with its folders: in a new project, and after `spec.py restructure` in a repository with code. It has the question and the record. The skill `design-approaches` has how to show the options. `### Design Approach` of `design.md` has the choice, and `DESIGN_APPROACH` of the lint checks that it names the selected one. An "approach" is the way to build a change, so always write "design approach" for the structure. The tests are `Restructure` and `NewProject` of `tests/test_spec.py`.
- `SKILL.md` has the rules to ask the user: rounds of at most 4 questions with the question tool of the harness. A phase file does not repeat them.
- `phases/companions.md` offers the companion skills and the missing lint, format and type tools. `spec.py offer` prints the open offers and records the answers. A no goes to `.specs/offers.json` and holds for the repository. The explorer finds the tools and the gaps (`**Tools:**`, `**Missing:**`), so no script knows a language (ADR-0001). The step `companions` holds the design until each selected skill exists. `checks/guide.md` has the settings and the hooks, and `checks/check_file.py` is the hook that a task copies into the repository of the user. The tests are `tests.test_checks`, and `Checks` of `tests/test_spec.py`. The evals must not get these questions: `no_offers` of `make_repo.py` records a no.
- `phases/sync.md` has one gate for all documents from the first changed one on. The gate shows a diff. The state key `sync` has the documents and the phase after the gate.
- `phases/options.md` answers a user who asks for other or better options, in the request (`spec.py asked`) or in a later reply. `SKILL.md` and each phase with a question name it. Its tests are `Asked` and `OptionLinks`.
- `phases/diagnose.md` and `templates/diagnosis.md` prove a bug before `bugfix.md`. The main agent does this work, and starts `spec-e2e` only for the running app. It also finds the test command, because no explorer runs in a bugfix. `spec.py diagnosed` checks the form of `diagnosis.md`, because it is a working file. Its bad cases are in `Diagnose` of `tests/test_spec.py`, not in `BAD`.
- `skills/spec/phases/` hold the steps of the main agent for each phase. `SKILL.md` only routes.
- The scripts are inside the skill folder, because each harness knows only the skill base folder.
- `evals/fixtures/` has the kinds of fixtures for `make_repo.py`: `lending`, `fresh`, `shop`, `expenses`, `expenses-upload`, `asset-storage`, `invoices-go` and `shop-core` (a saved spec at a gate; `shop` is `shop-core` after its required tasks), `assets-app`, `desk/<variant>`, `done/<spec>` and `steering/<id>`. `evals/README.md` tells which eval uses each one. `evals/STORIES.md` has the user stories of the `spec` evals (1 to 23): change the story and the case together. Evals 3 to 23 start from the base app `evals/fixtures/assets-app/`: its README has the start and test commands. `evals/start.py` checks that the app of eval 1 starts from a clean checkout. Commit `0fe7b3b` has the old evals.
- `tests/specs/` has good specs. They must lint with no finding.
- `skills/spec-steering/scripts/steering.py` finds the project types and versions, searches skills.sh (`skills`), writes the How to Use and Rules of a `coding-standards` skill (`index`), gives the rules for the files of a task (`rules`), and lints the skill. A rule is only for what no test, linter or decision record catches (DESIGN.md §10, The filter). `topics.md` is its topic list. `sources.md` has the docs rules and the rules for outside skills. `tests/standards/coding-standards/` is the good example: it must lint with 0 errors and 0 warnings against `evals/fixtures/lending`. `steering.py readme` lints a project overview of `templates/README.md`. `tests/readme/` is its good example over a copy of `evals/fixtures/lending`.
- `skills/spec-setup/verify.md` has the steps that create a `verify-<app>` skill in the repository of the user. `scripts/verify_lint.py` lints that skill. `tests/verify/verify-shop/` is the good example for `evals/fixtures/shop`: each of its commands ran on that app. `spec-e2e` drives the running app with such a skill, and `spec-implementer` writes all tests, also the end-to-end tests.
- `skills/spec-system/` designs a system of several specs. `phases/new.md` of `spec` offers it. `new --system <path>` gives the document to each phase as the `SYSTEM` line (`system_design` of `spec.py`). It has no script and no lint, because the user reads and approves the document. `templates/system.md` has the parts of `docs/system/<name>.md`. `tests/system/ticket-sales.md` is the good example: its SQL ran on Postgres, and its prices are from the official price list. `tests.test_system` checks that the template, its guide and the example have the same parts.
- `skills/spec-adr/` writes the ADRs in `docs/adr/`. `spec.py approve` prints the `ADR` question when the design is final, and `spec.py decisions` gives the candidates. `spec.py` also lists the ADRs in the brief of `spec-explorer`, and puts the selected ones in the brief of the documents. `scripts/adr.py` finds the convention of the repository and lints the files. `tests/adr/` has the good examples for `evals/fixtures/lending`. Each rule of `adr.py` has a bad case in `BAD` of `tests/test_adr.py`.
- `skills/design-patterns/` selects one of the 22 GoF patterns. `patterns/` has one file for each pattern. Its frontmatter `impact` comes from the refactoring.guru popularity and complexity ratings, with the rule in the Impact Levels table of `SKILL.md`. `tests.test_design_patterns` checks the files against the tables of `SKILL.md`.
- `skills/database-design/` has the rules of four SQL engines: `references/<engine>/<rule>.md`. `postgres/` is a copy of a skill of Supabase (NOTES.md §3): keep its words and its `LICENSE`. A rule has the same file name for each engine. A rule that an engine does not have needs a row in `SKILL.md`. `tests/sql/<engine>.sql` has the tables for the examples of the rules. Put a statement that no example proves into the claims of `tests/sql_check.py`.

## Change of the spec format

The lint checks only what the next step must read: the form and the links (DESIGN.md §9). Most template rules are guidance and get no check. For each change of a template:

1. Do the goal check of `rules/spec-goal.md`.
2. Write the rule as guidance in `templates/`. If the reviewer must look for it, add it to `agents/spec-reviewer.md`.
3. Add a lint rule only if it passes the three questions of DESIGN.md §9. Then add its bad case to `BAD` in `tests/test_spec_lint.py`.
4. If a parser changes, check what `spec.py` reads from it: the extract, the gate summary and the fingerprint.
5. Update `tests/specs/` to the new format. Keep no example and no parser of the old one.
6. Update DESIGN.md §8 and §9 in the same edit.

## Push to main

A push to `main` needs a new version only if it changes `skills/` or `agents/`. A push of only evals, tests or docs keeps the version. The version is in `plugin.json` and `.claude-plugin/plugin.json`. The two values must be the same.

1. Run `git fetch origin`. Then run `git diff --stat origin/main...HEAD -- skills agents`. If it lists no file, do not bump the version, and stop here.
2. List the commits that are not on the remote and that changed the version:

   ```bash
   git log --oneline -G '"version"' origin/main..HEAD -- plugin.json .claude-plugin/plugin.json
   ```

3. If the command lists a commit, keep that version. One push gets one bump.
4. If the command lists no commit, bump the version in a new commit before the push. Use a minor bump for a new feature or a change of the spec format. Use a patch bump for all other changes.

## Constraints

- The scripts use only the Python standard library.
- `plugin.json` at the root is the portable manifest of the [Agent Plugins spec](https://agent-plugins.org/specification). It has only the fields of the 1.0.0 schema. Do not move to 1.1.0: Codex 0.179.0 refuses the 1.1.0 `$schema` with `missing or invalid plugin.json`. Claude Code does not read it, so `.claude-plugin/plugin.json` stays. Put each Claude Code field (for example `experimental`) only in `.claude-plugin/plugin.json`.
- Write all plugin prose in ASD-STE100. EARS keywords, code, quoted headings of the reference specs and `skills/database-design/references/postgres/` are exempt.
- Copy the layout and style of the reference specs (NOTES.md §7). Their example sections are not mandatory sections.
- Do not read the older plugin that also has the name `sdd`, because its design would bias this one. Do not run the reference CLI of NOTES.md §4: its 3 uses are spent.
- A real session costs credits. Run one only when the user asks, and ask where it stops. A format check stops at the gate of `tasks.md`.
- `evals/run.py` runs the evals of `evals/cases/`. The `spec` skill has one file for each gate that has an eval, and one `workflow.json` for the evals of the full workflow (`evals/README.md`, Case layout). `evals/grade.py` and `evals/benchmark.py` grade an iteration. Evals 28 to 31 check `/spec-setup verify`, and evals 32 to 38 check `spec-adr`. Git ignores the iteration folders.
- Tests leave no files in the user's harness configuration. Use project files or a temporary folder.

## Agent skills

### Issue tracker

GitHub Issues of `dtgbao/spec-driven-development`, through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the root, when they exist. `DESIGN.md` has the current decisions. See `docs/agents/domain.md`.

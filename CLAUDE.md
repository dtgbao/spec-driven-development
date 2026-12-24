# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

A plugin for spec-driven development: requirements, design, tasks, then tested code. [DESIGN.md](DESIGN.md) has the decisions. [NOTES.md](NOTES.md) has the evidence. [FACTORY.md](FACTORY.md) has the plan after version 1. [evals/README.md](evals/README.md) has the real sessions.

## Commands

Use `python3 -B`, so that no `__pycache__` folder stays.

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
python3 -B -m unittest tests.test_adr
```

```bash
python3 -B -m unittest tests.test_manifest
```

```bash
python3 -B -m unittest tests.test_grade tests.test_verify_evals
```

```bash
python3 -B -m unittest tests.test_design_patterns tests.test_principles
```

```bash
claude plugin validate --strict .
```

- `tests.test_spec_lint` takes 1 second. `tests.test_spec` takes about 70 seconds: select the affected tests with `-k`.
- Run the full suite only when the user asks.

## Architecture

- `skills/spec/scripts/spec.py` is the only writer of `.specs/<name>/.flow/state.json`. It selects the phase, opens and closes gates, writes the task extracts and runs the verify commands.
- `skills/spec/scripts/spec_lint.py` checks each artifact. `spec.py` imports its parsers (`Spec`, `parse_tasks`, `parse_graph`).
- `skills/spec/templates/` are the source of truth for the spec format. `templates/rules.md` has the writing rules. `spec-author` reads them, and the main agent reads them in a quick spec (`phases/quick.md`). `templates/user-interface.md` has the form of the part `## User Interface` of `design.md`. The author opens it only for a change that a user sees or operates.
- `skills/spec/principles/` has the design principles, one file for each kind of change. The signal table of `templates/design.md` is the only router to them and to `design-patterns`. A principle file names no other file, no phase and no spec section. To add one, write the file and add its row. `tests.test_principles` checks this.
- `phases/diagnose.md`, `agents/spec-diagnoser.md` and `templates/diagnosis.md` prove a bug before `bugfix.md`. `spec.py diagnosed` checks the form of `diagnosis.md`, because it is a working file. Its bad cases are in `Diagnose` of `tests/test_spec.py`, not in `BAD`.
- `skills/spec/phases/` hold the steps of the main agent for each phase. `SKILL.md` only routes.
- The scripts are inside the skill folder, because each harness knows only the skill base folder.
- `evals/fixtures/` has 14 kinds of fixtures for `make_repo.py`: `lending`, `lending-renewal/intake` and `lending-renewal/requirements` (`lending` with the spec at that gate, for evals 17 and 39), `fresh`, `shop` (the shop-core app at the end of eval 6), `expenses` (modules to reuse and three offline cloud SDKs, for evals 40, 52 and 58), `expenses-upload` (`expenses` with the saved spec of eval 40 at a gate, for evals 42 to 45), `expenses-currency` (`expenses` with a saved bugfix spec at a gate, for evals 54 to 57), `expenses-remove` (`expenses` with a saved quick spec at a gate, for evals 60 and 61), and `assets` (`fresh` with a saved design-first spec of level high or low at a gate, for evals 62 to 64. Its design has planted defects). `gallery` is a small asset app with a planted bug, for eval 80. `steering/<id>` has the small apps for the evals of spec-steering. `desk/<variant>` has a loan desk that starts with no install, for the evals of the `verify-<app>` skill (46 to 51). `desk-bug/<proof>` is that desk with a bugfix spec before its diagnosis, one for each way to prove a bug (evals 65 to 68). `done/<spec>` is `expenses` with a finished spec and its code, for the evals of spec-adr (69 to 75). `expenses/adr` is `expenses` with an ADR that the request of eval 76 goes against.
- `tests/specs/` has good specs. They must lint with 0 errors and 0 warnings.
- `skills/spec-steering/scripts/steering.py` finds the project types and versions, searches skills.sh (`skills`), writes the How to Use, Topics and Quick Reference of a `coding-standards` skill (`index`), and lints the skill. `topics.md` is its topic list. `sources.md` has the docs rules and the rules for outside skills. `tests/standards/coding-standards/` is the good example: it must lint with 0 errors and 0 warnings against `evals/fixtures/lending`. `steering.py readme` lints a project overview of `templates/README.md`. `tests/readme/` is its good example over a copy of `evals/fixtures/lending`.
- `skills/spec-setup/verify.md` has the steps that create a `verify-<app>` skill in the repository of the user. `scripts/verify_lint.py` lints that skill. `tests/verify/verify-shop/` is the good example for `evals/fixtures/shop`: each of its commands ran on that app. `spec-e2e` drives the running app with such a skill, and `spec-implementer` writes all tests, also the end-to-end tests.
- `skills/spec-adr/` writes the ADRs in `docs/adr/`. `spec.py approve` prints the `ADR` question when the design is final, and `spec.py decisions` gives the candidates. `spec.py` also lists the ADRs in the brief of `spec-explorer`, and passes the selected ones to `spec-author`. `scripts/adr.py` finds the convention of the repository and lints the files. `tests/adr/` has the good examples for `evals/fixtures/lending` with the spec `good-feature`. Each rule of `adr.py` has a bad case in `BAD` of `tests/test_adr.py`.
- `skills/design-patterns/` selects one of the 22 GoF patterns. `patterns/` has one file for each pattern. Its frontmatter `impact` comes from the refactoring.guru popularity and complexity ratings, with the rule in the Impact Levels table of `SKILL.md`. `tests.test_design_patterns` checks the files against the tables of `SKILL.md`.

## Change of the spec format

A format change is not complete until the lint checks it. For each change of a template:

1. Find each new rule that a script can check. Add the check to `spec_lint.py`.
2. Add one bad case for each check to `BAD` in `tests/test_spec_lint.py`.
3. If a parser changes, check what `spec.py` reads from it: the extract, the gate summary and the fingerprint.
4. Update `tests/specs/` to the new format.
5. Break the example in each way that the new rule forbids. Each break must give its finding.
6. Update DESIGN.md §8 and §9 in the same edit.

A rule that needs judgment goes into `agents/spec-author.md` and `agents/spec-reviewer.md`, not into the lint.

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
- Write all plugin prose in ASD-STE100. EARS keywords, code and quoted headings of the reference specs are exempt.
- Copy the layout and style of the reference specs (NOTES.md §7). Their example sections are not mandatory sections.
- Do not read the older plugin that also has the name `sdd`, because its design would bias this one. Do not run the reference CLI of NOTES.md §4: its 3 uses are spent.
- A real session costs credits. Run one only when the user asks, and ask where it stops. A format check stops at the gate of `tasks.md`.
- `evals/run.py` runs the evals of `evals/cases/`. The `spec` skill has one file for each gate that has an eval, and one `workflow.json` for the evals of the full workflow (`evals/README.md`, Case layout). Evals 41 to 45 are the stages of eval 40, and evals 53 to 57 are the stages of eval 52 (bugfix), and evals 59 to 61 are the stages of eval 58 (quick): run them with `--jobs 5`. Evals 77 to 80 measure the time, the tokens and the cost of each workflow: run them with `--jobs 4`. Evals 46 to 51 check `/spec-setup verify` and the `verify-app` task. `evals/grade.py` and `evals/benchmark.py` grade an iteration. A change of an eval script needs no real session: grade `evals/iteration-1` again, with `--no-judge` to call no model. Git ignores the iteration folders. If `evals/iteration-1` is not on this machine, run `git archive 5315513 evals/iteration-1 | tar -x`.
- Tests leave no files in the user's harness configuration. Use project files or a temporary folder.

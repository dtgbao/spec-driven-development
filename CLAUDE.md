# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

A plugin that copies the Kiro spec workflows. [DESIGN.md](DESIGN.md) has the decisions. [NOTES.md](NOTES.md) has the evidence and the user's feedback. [FACTORY.md](FACTORY.md) has the plan after version 1. [evals/README.md](evals/README.md) has the real sessions.

## Commands

Use `python3 -B`, so that no `__pycache__` folder stays.

```bash
python3 -B -m unittest tests.test_spec_lint
```

```bash
python3 -B -m unittest tests.test_spec -k extract -k checkbox
```

```bash
python3 -B skills/spec-flow/scripts/spec_lint.py tests/specs/good-feature
```

```bash
python3 -B -m unittest tests.test_steering
```

```bash
claude plugin validate --strict .
```

- `tests.test_spec_lint` takes 1 second. `tests.test_spec` takes about 70 seconds: select the affected tests with `-k`.
- Run the full suite only when the user asks.

## Architecture

- `skills/spec-flow/scripts/spec.py` is the only writer of `.specs/<name>/.flow/state.json`. It selects the phase, opens and closes gates, writes the task extracts and runs the verify commands.
- `skills/spec-flow/scripts/spec_lint.py` checks each artifact. `spec.py` imports its parsers (`Spec`, `parse_tasks`, `parse_graph`).
- `skills/spec-flow/templates/` are the source of truth for the spec format. `templates/rules.md` has the writing rules. `spec-author` reads them, and the main agent reads them in a quick spec (`phases/quick.md`).
- `skills/spec-flow/phases/` hold the steps of the main agent for each phase. `SKILL.md` only routes.
- The scripts are inside the skill folder, because each harness knows only the skill base folder.
- `evals/fixtures/` has 3 fixtures for `make_repo.py`: `lending`, `fresh` and `shop` (the shop-core app at the end of eval 6).
- `tests/specs/` and `examples/book-holds/` are good specs. They must lint with 0 errors and 0 warnings.
- `skills/spec-steering/scripts/steering.py` finds the project types and versions, searches skills.sh (`skills`), and lints a `coding-standard` skill. `topics.md` is its topic list. `sources.md` has the docs rules and the rules for outside skills. `tests/standards/coding-standard/` is the good example: it must lint with 0 errors and 0 warnings against `evals/fixtures/lending`.

## Change of the spec format

A format change is not complete until the lint checks it. For each change of a template:

1. Find each new rule that a script can check. Add the check to `spec_lint.py`.
2. Add one bad case for each check to `BAD` in `tests/test_spec_lint.py`.
3. If a parser changes, check what `spec.py` reads from it: the extract, the gate summary and the fingerprint.
4. Update `tests/specs/` and `examples/book-holds/` to the new format.
5. Break the example in each way that the new rule forbids. Each break must give its finding.
6. Update DESIGN.md §7, §8 and §14 in the same edit.

A rule that needs judgment goes into `agents/spec-author.md` and `agents/spec-reviewer.md`, not into the lint.

## Constraints

- The scripts use only the Python standard library.
- Write all plugin prose in ASD-STE100. EARS keywords, code and quoted Kiro headings are exempt.
- Copy the Kiro layout and style. Its example sections are not mandatory sections.
- Do not read the older `sdd` plugin. Do not run `kiro-cli`: its 3 uses are spent.
- A real session costs credits. Run one only when the user asks, and ask where it stops. A format check stops at the gate of `tasks.md`.
- `evals/run.py` runs the evals of `evals/evals.json`. `evals/grade.py` and `evals/benchmark.py` grade an iteration. A change of an eval script needs no real session: grade `evals/iteration-1` again.
- Tests leave no files in the user's harness configuration. Use project files or a temporary folder.

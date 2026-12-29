# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

A plugin that turns a request into agreed requirements, a design and tasks, and then proves the result. It works for any project in any language. [rules/spec-goal.md](rules/spec-goal.md) has the goal check for each change of a skill. [GLOSSARY.md](../GLOSSARY.md) has the words. [DESIGN.md](../DESIGN.md) has the decisions. [NOTES.md](../NOTES.md) has the evidence. [FACTORY.md](../FACTORY.md) has the plan after version 1. [evals/README.md](../evals/README.md) has the real sessions.

## Commands

[Taskfile.yml](../Taskfile.yml) has all commands. It includes `tests/Taskfile.yml` as `test` and `evals/Taskfile.yml` as `eval`. Run each task from the root. Install [Task](https://taskfile.dev/docs/installation) first. In the docs, "task" alone is a task of a spec (`GLOSSARY.md`).

```bash
# Tests
task test -- tests.test_spec_lint            # one module, in 1 second
task test -- tests.test_spec -k extract      # about 30 seconds with no -k
task test:all                                # the full suite, only when the user asks

# Checks, before each commit
task check                                   # lint, format:check, types and validate
task format                                  # writes the files
task lint:spec -- tests/specs/good-feature

# Before a release
task test:stack                              # calls the registries and gh. Then set the `Checked:` dates
task test:sql                                # all engines in Docker, about 3 minutes
task test:sql -- mysql                       # one engine, after a change of its rules

# Before a push to main
task version

# Evals: evals/README.md has the tasks. The ones that cost credits ask first
task --list
```

- `task --summary <name>` prints the options and the limits of a task.
- Add `--yes` to a task that asks only after the yes of the user.
- For a Python script with no task, use `python3 -B`, so that no `__pycache__` folder stays.
- The tests of `tests.test_spec` call `spec.main` in their own process. Use `self.cli` only for a test of the command line itself or of two parallel processes.

## Where a change also goes

[DESIGN.md](../DESIGN.md) has the architecture: §2 the files, §3 the commands of `spec.py`, §8 the spec format, §9 the lint, §13 the tests. This table has only what a change can miss.

| Change | Also |
|---|---|
| A new file in `skills/spec/principles/` | Its row in the signal table of `templates/design.md`. The file names no other file, no phase and no spec section |
| A new option in `tech-stack` | Its package in `PACKAGES` of `tests/stack_check.py` |
| A new table in `tech-stack` | Its row in the index of `SKILL.md`, and its folder in `design-approaches`. `infrastructure.md` has no folder, because it is for all platforms |
| A file of `design-approaches` | Its row in the overview. Run its `## Code`, because the tests check only the paths and the imports. `## Code` stays the last part: the agent reads the options only up to it |
| A pattern of `design-patterns` | Its `impact` follows the Impact Levels table of `SKILL.md` |
| A rule of `database-design` | The same file name for each engine, or a row in `SKILL.md`. A statement that no example proves goes into the claims of `tests/sql_check.py` |
| A lint rule | Its bad case in `BAD` of its test file. The bad cases of `diagnosis.md` are in `Diagnose` of `tests/test_spec.py` |
| A new question about a companion skill or a check tool | `no_offers` of `make_repo.py`, because the evals must not get it |
| An eval of the `spec` skill | Its story in `evals/STORIES.md` |
| A version of ruff or ty | `Taskfile.yml` and `.claude/hooks/check_python.py` |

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

1. Run `task version`. It fetches `origin`, lists the changes of `skills/` and `agents/`, and then the commits that changed the version.
2. If it lists no change, do not bump the version.
3. If it lists a commit, keep that version. One push gets one bump.
4. Else bump the version in a new commit before the push. Use a minor bump for a new feature or a change of the spec format. Use a patch bump for all other changes.

## Constraints

- The scripts use only the Python standard library.
- `plugin.json` at the root is the portable manifest of the [Agent Plugins spec](https://agent-plugins.org/specification). It has only the fields of the 1.0.0 schema. Do not move to 1.1.0: Codex 0.179.0 refuses the 1.1.0 `$schema` with `missing or invalid plugin.json`. Claude Code does not read it, so `.claude-plugin/plugin.json` stays. Put each Claude Code field (for example `experimental`) only in `.claude-plugin/plugin.json`.
- Write all plugin prose in ASD-STE100. EARS keywords, code, quoted headings of the reference specs and `skills/database-design/references/postgres/` are exempt.
- Copy the layout and style of the reference specs (NOTES.md §7). Their example sections are not mandatory sections.
- Do not read the older plugin that also has the name `sdd`, because its design would bias this one. Do not run the reference CLI of NOTES.md §4: its 3 uses are spent.
- A real session costs credits. Run one only when the user asks, and ask where it stops. A format check stops at the gate of `tasks.md`.
- Tests leave no files in the user's harness configuration. Use project files or a temporary folder.

## Agent skills

### Issue tracker

GitHub Issues of `dtgbao/spec-driven-development`, through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the root, when they exist. `DESIGN.md` has the current decisions. See `docs/agents/domain.md`.

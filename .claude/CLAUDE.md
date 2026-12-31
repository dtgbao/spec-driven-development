# CLAUDE.md

This file gives Claude Code (claude.ai/code) the rules for work in this repository.

This plugin turns a request into agreed requirements, a design and tasks. Then it proves the result. It works for any project in any language.

| File | Contents |
|---|---|
| [rules/spec-goal.md](rules/spec-goal.md) | The goal check for each change of a skill or an agent |
| [rules/evals.md](rules/evals.md) | The rules for each new or changed eval, and for a check that fails |
| [GLOSSARY.md](../GLOSSARY.md) | The words |
| [DESIGN.md](../DESIGN.md) | The architecture and the decisions |
| [NOTES.md](../NOTES.md) | The evidence |
| [FACTORY.md](../FACTORY.md) | The plan after version 1 |
| [evals/README.md](../evals/README.md) | The real sessions |

Claude Code loads `spec-goal.md` when you open or edit a file of `skills/` or `agents/` with a file tool, but not when a script changes it. `.claude/hooks/goal_check.py` asks for the goal check at the end of a turn that changes these folders. Claude Code loads `evals.md` when you open a case, a fixture, a check or a saved run of `evals/` with a file tool. If you use a script for this, read `evals.md` first. It does not load the other files. `DESIGN.md`, `NOTES.md` and `evals/README.md` are long. Find the applicable section, and read only that section.

## Commands

[Taskfile.yml](../Taskfile.yml) has all commands. It includes `tests/Taskfile.yml` as `test` and `evals/Taskfile.yml` as `eval`. Install [Task](https://taskfile.dev/docs/installation) first. Run each command from the root. In the docs, "task" alone is a task of a spec (`GLOSSARY.md`).

```bash
# Tests
task test -- tests.test_spec_lint            # one module, in 1 second
task test -- tests.test_spec -k extract      # about 30 seconds without -k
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

# Evals: evals/README.md has the commands. The ones that cost credits ask first
task --list
```

- `task --summary <name>` prints the options and the limits of a command.
- Some commands ask before they start. Add `--yes` only after the user says yes.
- If a Python script has no command, run it with `python3 -B`. Then no `__pycache__` folder stays.
- The tests of `tests.test_spec` call `spec.main` in their own process. Use `self.cli` only to test the command line itself or two parallel processes.

## Where a change also goes

`DESIGN.md` has the architecture: §2 the files, §3 the commands of `spec.py`, §8 the spec format, §9 the lint, §13 the tests. This table has only the steps that are easy to miss.

| Change | Also do this |
|---|---|
| A new file in `skills/spec/principles/` | Add its row to the signal table of `skills/spec/templates/design.md`. In the new file, name no other file, no phase and no spec section |
| A new option in `tech-stack` | Add its package to `PACKAGES` in `tests/stack_check.py` |
| A new table in `tech-stack` | Add its row to the index in `SKILL.md`. Add its folder to `design-approaches`. `infrastructure.md` has no folder, because it is for all platforms |
| A file of `design-approaches` | Add its row to the overview. Run the code of its `## Code` part, because the tests do not run it. Keep `## Code` as the last part, because the agent reads the options only up to it |
| A pattern of `design-patterns` | Set its `impact` from the Impact Levels table of `SKILL.md` |
| A rule of `database-design` | Use the same file name for each engine, or add a row to `SKILL.md`. If no example proves a statement, add the statement to the claims in `tests/sql_check.py` |
| A rule of `security` | Write what must be true. Add code only if words cannot show the rule, in 12 lines or fewer, and look it up in the official docs. Add its test to `## Verify`. A new topic also gets its row in `SKILL.md`, with the words of its `Read this for` line |
| A field of `skills/security/templates/report.md` | Write it in `render_finding` of `skills/spec/scripts/scan.py`. `tests/test_scan.py` compares the two |
| A field of the report file of `spec-scanner` | Change `FORM` and `check_shape` in `scan.py`, and the example in `agents/spec-scanner.md` |
| A rule of `devsecops` | Look up each commit and digest. Run the example through its tool, for example `uvx zizmor` for a workflow |
| A scanner of `devsecops` | Add its repository to `PACKAGES` in `tests/stack_check.py`, table `scanners` |
| A lint rule | Add its bad case to `BAD` in its test file. For `diagnosis.md`, add the bad case to `Diagnose` in `tests/test_spec.py` |
| A new question about a companion skill or a check tool | Add it to `no_offers` in `evals/fixtures/make_repo.py`, because the evals must not get the question |
| An eval of the `spec` skill | Add its story to `evals/STORIES.md` |
| A version of ruff or ty | Change it in `Taskfile.yml` and in `.claude/hooks/check_python.py` |

## Change of the spec format

The lint checks only what the next step must read: the form and the links (DESIGN.md §9). Most template rules are guidance and get no check. For each change of a template, do these steps:

1. Do the goal check of `spec-goal.md`.
2. Write the rule as guidance in `skills/spec/templates/`. If the reviewer must look for it, add it to `agents/spec-reviewer.md`.
3. Add a lint rule only if it passes the three questions of DESIGN.md §9. Then add its bad case to `BAD` in `tests/test_spec_lint.py`.
4. If a parser changes, check what `spec.py` reads from it: the extract, the gate summary and the fingerprint.
5. Change `tests/specs/` to the new format. Keep no example and no parser of the old format.
6. Change DESIGN.md §8 and §9 in the same edit.

## Push to main

A push to `main` needs a new version only if it changes `skills/` or `agents/`. A push of only evals, tests or docs keeps the version. The version is in `plugin.json` and in `.claude-plugin/plugin.json`. The two values must be the same.

1. Run `task version`. It fetches `origin` and lists the changes of `skills/` and `agents/`. Then it lists the commits that changed the version.
2. If it lists no change, keep the version.
3. If it lists a commit, keep the version of that commit. One push gets one bump.
4. If it lists a change and no commit, bump the version in a new commit before the push.
   - For a new feature or a change of the spec format, use a minor bump.
   - For all other changes, use a patch bump.

## Constraints

- **Scripts:** Use only the Python standard library.
- **Portable manifest:** `plugin.json` at the root follows the [Agent Plugins spec](https://agent-plugins.org/specification). Use only the fields of the 1.0.0 schema. Do not move to 1.1.0. Codex 0.179.0 refuses the 1.1.0 `$schema` with `missing or invalid plugin.json`.
- **Claude Code manifest:** Claude Code does not read the root `plugin.json`, so keep `.claude-plugin/plugin.json`. Put each Claude Code field, for example `experimental`, only in that file.
- **Prose:** Write all plugin prose in ASD-STE100. This rule does not apply to:
  - EARS keywords and code
  - quoted headings of the reference specs
  - `skills/database-design/references/postgres/`
  - the rules of `skills/security/` that come from codeguard, and its `templates/report.md`. New rules are in ASD-STE100
- **Layout:** Copy the layout and the style of the reference specs (NOTES.md §7). Their example sections are not mandatory.
- **Older plugin:** Do not read the older plugin that also has the name `sdd`. Its design would bias this one.
- **Reference CLI:** Do not run the reference CLI of NOTES.md §4. Its 3 permitted uses are spent.
- **Real sessions:** A real session costs credits. Run one only when the user asks, and ask where it stops. A format check stops at the gate of `tasks.md`.
- **Test files:** Tests leave no files in the harness configuration of the user. Use project files or a temporary folder.

## Agent skills

### Issue tracker

GitHub Issues of `dtgbao/spec-driven-development`, through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the root, when they exist. `DESIGN.md` has the current decisions. See `docs/agents/domain.md`.

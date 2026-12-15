# Evals

Real sessions on the fixture app, 2026-12-14. The user answers are scripted. Claude Code ran with `--model sonnet --plugin-dir`, with the user plugins off.

| Claude Code run | State | Peak context | Full suite | Cost (USD) |
|---|---|---|---|---|
| [requirements-first](claude-code/requirements-first/transcript.md) (with analyze) | done | 83,229 | 28 tests pass | 5.13 |
| [design-first](claude-code/design-first/transcript.md) | done | 73,680 | 17 tests pass | 2.71 |
| [bugfix](claude-code/bugfix/transcript.md) | done | 66,883 | 23 tests pass | 2.23 |
| [quick](claude-code/quick/transcript.md) | done | 52,798 | 16 tests pass | 1.28 |
| [bugfix, new sessions](claude-code/bugfix-new-sessions/transcript.md) (with analyze) | done, 5 sessions | 45,301 | 14 tests pass | 2.36 |
| [sync](claude-code/sync/transcript.md) of the quick run, with one rejected review | done | 54,058 | 17 tests pass | 1.74 |
| [requirements format, Sonnet 5.5 medium](claude-code/requirements-format-sonnet-medium/transcript.md) | stopped by plan after `requirements.md` | 46,817 | baseline only | 0.35 |
| [Kiro layout, Sonnet 5.5 medium](claude-code/kiro-layout-sonnet-medium/transcript.md) | stopped after `tasks.md` | 49,556 | not run | 2.03, build not included |
| [Kiro format with optional property steps, Sonnet 5.5 medium](claude-code/kiro-format-sonnet-medium/transcript.md) | stopped by plan at the `tasks.md` gate | 50,861 | baseline only | 1.58 |
| [Full-stack shop on an empty repository, Sonnet 5.5 high](claude-code/shop-fullstack-sonnet-high/transcript.md) | stopped by plan at the `tasks.md` gate | 61,516 | no code yet | 4.51 |
| [Shop execute, parallel mode, Sonnet 5.5 high](claude-code/shop-execute-parallel/transcript.md), 2026-12-15 | stopped by plan at `CHOOSE`, 22 of 22 required tasks | 69,905 | each wave check green | 1.93 |
| [Shop execute, serial mode, Sonnet 5.5 high](claude-code/shop-execute-serial/transcript.md), 2026-12-15 | `BLOCKED` on task 2, then unblocked, then `CHOOSE`, 22 of 22 | 52,032 | each wave check green | 1.42 (the second turn reports this; not clear if it includes the first) |
| [Shop execute, single mode, Sonnet 5.5 high](claude-code/shop-execute-single/transcript.md), 2026-12-15 | stopped by plan at `CHOOSE`, 22 of 22 required tasks | 41,538 (the implementer peak is 101,125) | each wave check green | 1.13 |

The baseline with the test settings and no plugin is 33,035 tokens. The plugin was corrected between turns, so the first four runs did not use one fixed version. The two runs "new sessions" and "sync" used the final scripts from the bugfix gate and the requirements gate to the end. After them, one line about agent names in `SKILL.md` changed. One more session checked that line.

Other harnesses, one subagent each: [codex](codex), [copilot](copilot), [devin](devin).

Each Claude Code folder has `transcript.md`, `summary.json`, `specs/`, `change.diff` and `turns/` (the full streams). The streams and the sessions of the other harnesses have local paths and tool lists. Examine them before you publish this folder.

Run a turn: `python3 evals/run_turn.py <work folder> <run> "<message>" [--new-session]`. Then copy the result: `python3 evals/collect.py <work folder> <run> claude-code/<name>`.

The two execute runs started at the same tasks gate. `subagents.txt` in each folder has the tokens of each implementer, from the saved transcripts. The stream of `claude -p` has only part of the subagent usage. Run them with `--services`: the sandbox then reaches the package registries, Docker and localhost.

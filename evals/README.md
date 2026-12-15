# Evals

Real sessions on the full-stack shop, 2026-12-15. The shop is a FastAPI, Postgres and Next.js app on an empty repository. The user answers are scripted. Claude Code ran with `--model sonnet --effort high --plugin-dir`, with the user plugins off.

| Claude Code run | State | Peak context | Full suite | Cost (USD) |
|---|---|---|---|---|
| [Shop spec, from the request to `tasks.md`](claude-code/shop-fullstack-v2-sonnet-high/transcript.md) | stopped by plan at the `tasks.md` gate | 56,926 | no code yet | 4.72 |
| [Shop execute, parallel mode](claude-code/shop-execute-parallel/transcript.md) | stopped by plan at `CHOOSE`, 22 of 22 required tasks | 69,905 | each wave check green | 1.93 |
| [Shop execute, serial mode](claude-code/shop-execute-serial/transcript.md) | `BLOCKED` on task 2, then unblocked, then `CHOOSE`, 22 of 22 | 52,032 | each wave check green | 1.42 (the second turn reports this; not clear if it includes the first) |
| [Shop execute, single mode](claude-code/shop-execute-single/transcript.md) | stopped by plan at `CHOOSE`, 22 of 22 required tasks | 41,538 (the implementer peak is 101,125) | each wave check green | 1.13 |

The spec run is from before the working files moved to `.flow/`. The three execute runs start at the same tasks gate, with the `tasks.md` of the spec run. `subagents.txt` in each execute folder has the tokens of each implementer, from the saved transcripts. The stream of `claude -p` has only part of the subagent usage.

Other harnesses, one subagent each, with plugin version 0.1.0 of 2026-12-14: [codex](codex), [copilot](copilot), [devin](devin).

Each Claude Code folder has `transcript.md`, `summary.json`, `specs/` and `turns/` (the full streams). The streams and the sessions of the other harnesses have local paths and tool lists.

Run a turn: `python3 evals/run_turn.py <work folder> <run> "<message>" [--new-session] [--services]`. With `--services`, the sandbox reaches the package registries, Docker and localhost. Then copy the result: `python3 evals/collect.py <work folder> <run> claude-code/<name>`.

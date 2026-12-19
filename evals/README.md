# Evals

These evals run the plugin in real Claude Code sessions on two fixtures. A script plays the user, and a grader checks the results.

Two kinds of eval exist:

| Kind | What it checks | Files | Runner |
|---|---|---|---|
| Plugin | The router of Claude Code starts `spec-flow` on a real prompt, or stays quiet. Each case runs with the plugin and without it. | `plugin/` (empty now) | `claude plugin eval` |
| Behavioral | A full session follows the workflow from the prompt to the gate or to the code. | `cases/<skill>.json`, `iteration-*/` | `run.py`, `grade.py`, `benchmark.py` |

## Files

| File | What it does |
|---|---|
| `cases/spec-flow.json` | Evals 1 to 6: harnesses, fixture, stages, simulated-user script, stop rule and expectations. |
| `cases/spec-steering.json` | Evals 7 to 10, in the same format. |
| `cases.py` | Loads the evals of each `cases/*.json` file. `run.py` and `grade.py` import it. An eval id is unique over all files. |
| `fixtures/lending/` | The lending library app. `tests/test_spec.py` and `tests/test_steering.py` use it too. |
| `fixtures/fresh/` | A new bookings project: a README and two manifests with pinned versions. No code. |
| `fixtures/shop/` | The shop-core app at the end of eval 6: FastAPI, Postgres, Next.js, and `.specs/shop-core/` at `CHOOSE` in single mode. |
| `fixtures/make_repo.py` | Makes a Git repository of a fixture. `lending` gets a history with the reasons of the rules. `fresh` gets one commit. `shop` gets no commit, as in the eval-6 run. |
| `run.py` | Runs the Claude Code evals, one `claude -p` call for each user turn. |
| `run_turn.py` | Plays one user turn. `run.py` imports it. You can also play a turn by hand. `--ask` turns on `AskUserQuestion`. |
| `collect.py` | Copies one finished run from its work folder to its run folder. Writes `outputs/` and `timing.json`. |
| `grade.py` | Checks each run against its expectations. Writes `grading.json`. It runs `spec_lint.py` and `steering.py lint`. |
| `benchmark.py` | Combines the gradings of one iteration into `benchmark.json` and `benchmark.md`. |

## Evals

| # | Eval | Skill | Harness | Fixture | Iteration |
|---|---|---|---|---|---|
| 1 | intake-explorer | `spec-flow` intake step 1 | Codex, Copilot, Devin | lending | 0 |
| 2 | analyst-effort | the `spec-analyst` agent | Devin | lending | 0 |
| 3 | shop-spec | `spec-flow`, requirements-first, to the `tasks.md` gate | Claude Code | empty | 1 |
| 4 | shop-execute-parallel | `spec-flow` execute, parallel mode | Claude Code | from eval 3 | 1 |
| 5 | shop-execute-serial | `spec-flow` execute, serial mode | Claude Code | from eval 3 | 1 |
| 6 | shop-execute-single | `spec-flow` execute, single mode | Claude Code | from eval 3 | 1 |
| 7 | lending-steering-review | `spec-steering new`, then a quick spec with two reviews | Claude Code | lending | — |
| 8 | shop-steering-review | `spec-steering new`, then the last task and the review loop | Claude Code | shop (before: from eval 6) | — |
| 9 | fresh-steering-sources | `spec-steering new` on a new project: outside skills and the docs | Claude Code | fresh | — |
| 10 | shop-steering-sources | `spec-steering new` on shop-core: code rules checked on the docs | Claude Code | shop | 3 |

Each skill has one file in `cases/`. An eval goes into the file of the skill that its first stage starts. Evals 7 and 8 also run `spec-flow` in stage 2. Eval 2 tests the `spec-analyst` agent of `spec-flow`.

An eval with `—` has no current run. Run it again to get a result. The runs of evals 7, 8 and 9 were removed on 2026-12-19: they came before the spec-steering changes of 2026-12-17 and failed the current lint. Iteration-3 replaces the iteration-2 run of eval 10, so iteration-2 was removed too. Git history keeps them.

## Iterations

Git ignores `iteration-*/`, so the links below open only on a machine that has the runs. Commit `5315513` is the last commit that holds them. To get a run back without adding it to Git:

```bash
git archive 5315513 evals/iteration-1 | tar -x
```

`iteration-0`: one session for each harness, with plugin version 0.1.0 of 2026-12-14. The user played them by hand. Only Claude Code has a runner, so `run.py` cannot run evals 1 and 2 again. Each `outputs/` folder holds the raw session of the harness.

`iteration-1`: Claude Code with `--model sonnet --effort high --plugin-dir`, with the user plugins off. The runs are from 2026-12-15. The user played them by hand with `run_turn.py`, from fixed answers. `cases/` holds those answers as a simulated-user script. The shop is a FastAPI, Postgres and Next.js app on an empty repository.

| Eval | State | Peak context | Full suite | Cost (USD) |
|---|---|---|---|---|
| [3 shop-spec](iteration-1/eval-3-shop-spec/claude-code/run-1/outputs/transcript.md) | stopped by plan at the `tasks.md` gate | 56,926 | no code yet | 4.72 |
| [4 shop-execute-parallel](iteration-1/eval-4-shop-execute-parallel/claude-code/run-1/outputs/transcript.md) | stopped by plan at `CHOOSE`, 22 of 22 required tasks | 69,905 | each wave check green | 1.93 |
| [5 shop-execute-serial](iteration-1/eval-5-shop-execute-serial/claude-code/run-1/outputs/transcript.md) | `BLOCKED` on task 2, then unblocked, then `CHOOSE`, 22 of 22 | 52,032 | each wave check green | 1.42 (the second turn reports this; not clear if it includes the first) |
| [6 shop-execute-single](iteration-1/eval-6-shop-execute-single/claude-code/run-1/outputs/transcript.md) | stopped by plan at `CHOOSE`, 22 of 22 required tasks | 41,538 (the implementer peak is 101,125) | each wave check green | 1.13 |

[iteration-1/benchmark.md](iteration-1/benchmark.md) has the grades: 31 of 31.

Notes on iteration-1:

- The spec run is from before the working files moved to `.flow/`. The three execute runs start at the same tasks gate, with the `tasks.md` of the spec run.
- `subagents.txt` in each execute folder has the tokens of each implementer, from the saved transcripts. The stream of `claude -p` has only part of the subagent usage.
- Some hand-played turns are not in the script, for example a retry after a plugin fix.

`iteration-3`: eval 10 on 2026-12-17, with Sonnet and the question tool (`"ask": true`). It checks the `--standards` search and the new questions. [iteration-3/benchmark.md](iteration-3/benchmark.md) has the grades: 9 of 9.

| Eval | Result | Peak context | Cost (USD) |
|---|---|---|---|
| [10 shop-steering-sources](iteration-3/eval-10-shop-steering-sources/claude-code/run-1/outputs/transcript.md) | 8 questions with `AskUserQuestion`: a title of words, full-answer options, the recommended option first. No item code in the replies. Lint: 0 errors | 212,250 | 2.87 in 3 turns |

Notes on iteration-3:

- `steering.py skills --standards` ran, but it stopped with an uncaught `http.client.IncompleteRead` for each framework. The sandbox cut the chunked response of skills.sh after 4,090 bytes. Outside the sandbox the search works. So the run read no outside skill. Now the search asks for gzip, and a cut reply gets 3 tries. In the sandbox, 12 of 12 searches then passed on the first try.
- The script answered the folder question with the recommended `.claude/skills/`, and the session cannot write there. Turn 2 sent the script, and the session wrote `coding-standards-draft/`. Now `"answers"` gives the folder of the script.

## Plugin evals

`claude plugin eval` (Claude Code 2.1.269 or later) loads the plugin and runs each case of `plugin/` in two arms: with the plugin and without it. `experimental.evals` in `.claude-plugin/plugin.json` points it to `plugin/`, so it does not read the fixtures as cases. The reports go to `plugin/results/`, and Git ignores them. Each run and each `llm` grader costs credits. Run a case only when the user asks.

`plugin/` holds no case now. Add a case only for a real routing issue: a real prompt that started `spec-flow` when it must not, or did not start it when it must. Copy the prompt as the user wrote it, and link the session or the issue in the `description`.

```bash
claude plugin eval . --case '<case>' --model claude-opus-5-5 --no-publish
```

- A case is a folder: `prompt.md` (frontmatter and the prompt) and one grader for each file in `graders/`.
- A case where the skill must start has two graders: `tool_used: Skill`, and an `llm` grader on what the skill adds to the reply. In a two-arm run the first is an indicator only.
- A case where the skill must not start has one grader: `tool_used: Skill` with `min: 0`, `max: 0` and `arm: both`.
- Only `spec-flow` can start by the model. `spec-setup` and `spec-steering` set `disable-model-invocation`.
- If a case fails, change the description of `spec-flow`, not the prompt. Then run all the cases again. Pin `--model` and write the Claude Code version next to each result.

## Run

A real session costs credits. Select the evals with `--eval`, and run one only when the user asks.

```bash
python3 -B evals/run.py evals/iteration-3 --eval 9
```

```bash
python3 -B evals/grade.py evals/iteration-3
```

```bash
python3 -B evals/benchmark.py evals/iteration-3
```

- `--model` and `--effort` override the main agent of each eval. The default is the model and effort of the eval in `cases/`.
- `--work` sets the folder of the repositories. The default is `<temp>/spec-evals/<iteration name>`. It must be outside this plugin, because Claude Code reads each `CLAUDE.md` above the working folder.
- An eval with `"fixture": {"from": 3}` starts from a copy of the repository at the end of eval 3, in the same work folder. `run.py` runs eval 3 first if its repository is not there.
- Evals 4, 5, 6 and 8 set `services`: the sandbox reaches the package registries, Docker and localhost. Docker must run.
- Evals 9 and 10 set `web`: the sandbox reaches skills.sh, and the session can use WebFetch for the docs.
- Evals 9 and 10 set `ask`. `claude -p` removes `AskUserQuestion`, so `run_turn.py` uses the control protocol of the Agent SDK: stream-json on stdin and `--permission-prompt-tool stdio`. It answers each question with the recommended option, or with the text of the first `answers` regex that matches. `transcript.md` shows each question and its answer.
- `fixtures/shop/` keeps `@PLUGIN@` in place of the plugin path of the old run. `make_repo.py` writes the path of this plugin back. Its `.specs/gitignore` becomes `.specs/.gitignore`, because that file would hide `.flow/` from the Git of this plugin.

## Stages and stop rules

Each stage starts a new session with its prompt. Each later turn sends the simulated-user script, until one of these holds:

- `state`: each key matches `state.json` of the spec, for example `{"phase": "tasks", "status": "awaiting_approval"}`.
- `done`: the spec has `tasks.md` and no `.flow/state.json`, because a done run deletes `.flow/`.
- `file`: the file exists and the reply asks nothing.
- The reply asks nothing, or the stage has used `max_turns`.

`setup` commands run in the repository before the prompt of a stage. Evals 7 and 8 move `coding-standards-draft/` into `.claude/skills/` and commit it, because `-p` refuses a write to `.claude/`. `{head}` in a prompt is the short id of `HEAD`.

## Layout

Each run writes `<iteration>/eval-<id>-<name>/claude-code/run-1/`:

- `outputs/transcript.md`: the user turns and the replies.
- `outputs/summary.json`: the state, the full suite, the peak context and the cost.
- `outputs/specs/`: the `.specs/` folder. `outputs/coding-standards/`: the skill that spec-steering wrote.
- `outputs/change.diff`: the code change against `HEAD`. An empty repository has none.
- `outputs/turns/`: the full streams. They have local paths and tool lists.
- `timing.json`: the time, tokens, turns, sessions, cost and stages. `grading.json`: the result of `grade.py`.

`eval_metadata.json` in each eval folder is a copy of the eval from `cases/`. Git ignores the iteration folders: a run stays on the machine that ran it, and this README keeps its results and notes.

To play one turn by hand, then copy the result:

```bash
python3 -B evals/run_turn.py <work folder> <run> "<message>" [--new-session] [--services] [--allow=RULE]
```

```bash
python3 -B evals/collect.py <work folder> <run> evals/<iteration>/eval-<id>-<name>/claude-code/run-1
```

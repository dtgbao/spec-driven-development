# Evals

These evals run the plugin in real Claude Code sessions on the fixtures below. A script plays the user, and a grader checks the results.

Two kinds of eval exist:

| Kind | What it checks | Files | Runner |
|---|---|---|---|
| Plugin | The router of Claude Code starts `spec` on a real prompt, or stays quiet. Each case runs with the plugin and without it. | `plugin/` (empty now) | `claude plugin eval` |
| Behavioral | A full session follows the workflow from the prompt to the gate or to the code. | `cases/`, `iteration-*/` | `run.py`, `grade.py`, `benchmark.py` |

## Files

| File | What it does |
|---|---|
| `cases/spec/<workflow>/<phase>-gate.json` | The evals of one gate of one workflow of the `spec` skill: harnesses, fixture, stages, simulated-user script, stop rule and expectations. See [Case layout](#case-layout). |
| `cases/spec/<workflow>/workflow.json` | The evals of the full workflow, from the request to done. |
| `cases/spec/agents.json` | Evals of one subagent of the `spec` skill, with no workflow. |
| `cases/spec-steering.json` | The evals of spec-steering, in the same format. |
| `cases/spec-setup.json` | The evals of `/spec-setup verify`, in the same format. |
| `cases/spec-adr.json` | The evals of spec-adr, in the same format. |
| `cases/design-patterns.json` | One eval for each pattern-selection problem. `accepted` lists the patterns that solve the problem, and `read` names a file that the agent must read. `grade.py` reads the Pattern line of the decision record of the reply: its first pattern must be in `accepted`. |
| `cases.py` | Loads the evals of each JSON file under `cases/`. `run.py` and `grade.py` import it. An eval id is unique over all files. |
| `fixtures/lending/` | The lending library app. `tests/test_spec.py` and `tests/test_steering.py` use it too. |
| `fixtures/fresh/` | A new bookings project: a README and two manifests with pinned versions. No code. |
| `fixtures/gallery/` | A small asset app that already does the request of evals 77 to 79. Python standard library only. The event loop of the server processes each file, so a large video stops the other pages. This is the planted bug of eval 80: do not correct it. |
| `fixtures/lending-renewal/intake/` | `.specs/loan-renewal/` at the intake gate of eval 16 (iteration-12, run 1), over `lending`. Its `intent.md` says that a return on the due date is free, but the code charges 0.25. Eval 17 checks that the requirements phase catches it. |
| `fixtures/lending-renewal/requirements/` | The same spec at the requirements gate of eval 17 (iteration-15, run 1). `requirements.md` has the correct fee, and `intent.md` keeps the false one. Eval 39 checks that the design uses the criteria. |
| `fixtures/shop/` | The shop-core app at the end of eval 6: FastAPI, Postgres, Next.js, and `.specs/shop-core/` at `CHOOSE` in single mode. |
| `fixtures/expenses/` | An expense-report app with modules to reuse: `config.py`, `errors.py`, `retry.py` and `files.py`. `src/cloudsdk/` has offline editions of the S3, Google Cloud Storage and Azure SDKs, with different calls and errors. Python standard library only. Evals 40, 41, 52 and 53 use it. |
| `fixtures/expenses-upload/` | The artifacts and the answers of the user from eval 40, iteration-27, corrected by hand. `make_repo.py` plays them through `spec.py` up to the gate `intake`, `requirements`, `design` or `tasks`, over `expenses`. Evals 42 to 45 start there. |
| `fixtures/desk/` | The loan desk of a library, for the evals of the running app. Python standard library only, so it starts in the sandbox with no install. `base/` has the rules and the data file. `cli/`, `web/`, `playwright/` and `broken/` make the variants. `verify-desk/` is a good skill, and each of its commands runs in `tests.test_verify_evals`. `renewal/` is a saved quick spec with the patches of its two code tasks. Evals 46 to 51 use it. `bugs/<proof>/` has four bugfix specs before their diagnosis, for evals 65 to 68. `make_repo.py` plays them as `desk-bug/<proof>`. The folder `ask` has no planted bug: do not add one. |
| `fixtures/expenses-currency/` | The artifacts and the answers of the user for a bugfix spec over `expenses`, written by hand. `make_repo.py` plays them up to the gate `intake`, `bugfix`, `design` or `tasks`. The bug is in `expenses` itself: an empty `BASE_CURRENCY` gives an empty base currency, and each rate lookup fails. Evals 54 to 57 start there. |
| `fixtures/expenses-remove/` | The artifacts and the answers of the user for a quick spec over `expenses`, written by hand. The change adds `Report.remove(expense_id)`. `make_repo.py` plays them up to the gate `intake` or `quick`. Evals 60 and 61 start there. |
| `fixtures/assets/` | The artifacts and the answers of the user for a design-first spec over `fresh`, written by hand. The request is asset storage with a dashboard. `make_repo.py` plays them as `assets-high/<gate>` (gate `intake` or `design`) and `assets-low/intake`. `design.md` has three planted defects for eval 64. Do not correct them. Evals 62 to 64 start there. |
| `fixtures/done/<spec>/` | The artifacts and the change of a finished run over `expenses`: `upload-service` (eval 40, iteration-34), `remove-expense` (eval 58, iteration-42) and `rate-lookup-fix` (eval 52, iteration-39). `make_repo.py` puts them in one commit. |
| `fixtures/adr/` | An older, accepted ADR that `upload-service` contradicts. `done/upload-service/adr` adds it to the repository, for eval 75. `expenses/adr` adds it to `expenses`, for eval 76. |
| `fixtures/make_repo.py` | Makes a Git repository of a fixture. `lending` gets a history with the reasons of the rules. `lending-renewal/<gate>` adds the `.specs` folder of that gate with no commit. `expenses` gets five commits with the reason of each module. `fresh` gets one commit. `shop` gets no commit, as in the eval-6 run. |
| `run.py` | Runs the Claude Code evals, one `claude -p` call for each user turn. `--jobs N` runs N evals at the same time. |
| `run_turn.py` | Plays one user turn. `run.py` imports it. You can also play a turn by hand. `--ask` turns on `AskUserQuestion`. |
| `collect.py` | Copies one finished run from its work folder to its run folder. Writes `outputs/` and `timing.json`. |
| `grade.py` | Checks each run against its expectations. Writes `grading.json`. It runs `spec_lint.py` and `steering.py lint`, and an LLM judge for the expectations that need judgment. |
| `benchmark.py` | Combines the gradings of one iteration into `benchmark.json` and `benchmark.md`. |

## Evals

| # | Eval | File | Harness | Fixture | Iteration |
|---|---|---|---|---|---|
| 1 | intake-explorer | `spec/quick/intake-gate.json` (step 1 only) | Codex, Copilot, Devin | lending | 0 |
| 2 | analyst-effort | `spec/agents.json`: the `spec-analyst` agent | Devin | lending | 0 |
| 11 | shop-intake | `spec/requirements-first/intake-gate.json`: a new project | Claude Code | empty | — |
| 16 | lending-renewal-intake | `spec/requirements-first/intake-gate.json`: a new feature in an existing project | Claude Code | lending | 12 |
| 17 | lending-renewal-requirements | `spec/requirements-first/requirements-gate.json`: each error and edge case that the issue leaves out | Claude Code | lending-renewal/intake | 24 |
| 12 | shop-requirements | `spec/requirements-first/requirements-gate.json` | Claude Code | from eval 11 | — |
| 39 | lending-renewal-design | `spec/requirements-first/design-gate.json`: a small change to existing code | Claude Code | lending-renewal/requirements | 19 |
| 13 | shop-design | `spec/requirements-first/design-gate.json` | Claude Code | from eval 12 | — |
| 14 | shop-tasks | `spec/requirements-first/tasks-gate.json` | Claude Code | from eval 13 | — |
| 4 | shop-execute-parallel | `spec/requirements-first/execute-gate.json`: parallel mode | Claude Code | from eval 14 | 1 |
| 5 | shop-execute-serial | `spec/requirements-first/execute-gate.json`: serial mode | Claude Code | from eval 14 | 1 |
| 6 | shop-execute-single | `spec/requirements-first/execute-gate.json`: single mode | Claude Code | from eval 14 | 1 |
| 15 | shop-workflow | `spec/requirements-first/workflow.json`: request to done, single mode, two reviews | Claude Code | empty | — |
| 40 | upload-workflow | `spec/requirements-first/workflow.json`: a request of one sentence for an existing app, to done | Claude Code | expenses | 25, 26, 27, 31, 34 |
| 41 | upload-intake | `spec/requirements-first/intake-gate.json`: stage 1 of eval 40 | Claude Code | expenses | 28, 29, 33 |
| 42 | upload-requirements | `spec/requirements-first/requirements-gate.json`: stage 2 of eval 40 | Claude Code | expenses-upload/intake | 28, 29, 33, 35 |
| 43 | upload-design | `spec/requirements-first/design-gate.json`: stage 3 of eval 40 | Claude Code | expenses-upload/requirements | 28, 29, 30, 33, 35 |
| 44 | upload-tasks | `spec/requirements-first/tasks-gate.json`: stage 4 of eval 40 | Claude Code | expenses-upload/design | 28, 32 |
| 45 | upload-execute | `spec/requirements-first/execute-gate.json`: stage 5 of eval 40, single mode and the review, to done | Claude Code | expenses-upload/tasks | 28, 33 |
| 46 | desk-verify-setup | `spec-setup.json`: `/spec-setup verify` on a command-line app, to a proven skill | Claude Code | desk/cli | 36, 37 |
| 47 | desk-web-tool | `spec-setup.json`: the tool question for a web app | Claude Code | desk/web | 36, 37 |
| 48 | desk-playwright-tool | `spec-setup.json`: the same app with Playwright tests | Claude Code | desk/playwright | 36, 37 |
| 49 | desk-broken-setup | `spec-setup.json`: an app that does not start | Claude Code | desk/broken | 36 |
| 50 | desk-verify-plan | `spec/quick/quick-gate.json`: V cases in the design, and the last task | Claude Code | desk/skill | 36, 37 |
| 51 | desk-verify-fail | `spec/quick/execute-gate.json`: the running app fails, then the rework and the review gate | Claude Code | desk/renewal | 36, 37, 38 |
| 52 | currency-workflow | `spec/bugfix/workflow.json`: a report of the symptom only, to done | Claude Code | expenses | 39, 48 |
| 53 | currency-intake | `spec/bugfix/intake-gate.json`: stage 1 of eval 52 | Claude Code | expenses | 39, 48 |
| 54 | currency-bugfix | `spec/bugfix/bugfix-gate.json`: stage 2 of eval 52 | Claude Code | expenses-currency/intake | 39, 40, 48 |
| 55 | currency-design | `spec/bugfix/design-gate.json`: stage 3 of eval 52 | Claude Code | expenses-currency/bugfix | 39, 40, 48 |
| 56 | currency-tasks | `spec/bugfix/tasks-gate.json`: stage 4 of eval 52 | Claude Code | expenses-currency/design | 39, 40, 48 |
| 57 | currency-execute | `spec/bugfix/execute-gate.json`: stage 5 of eval 52, single mode and the review, to done | Claude Code | expenses-currency/tasks | 39, 48 |
| 58 | remove-workflow | `spec/quick/workflow.json`: a small, clear change, to done | Claude Code | expenses | 41, 42 |
| 59 | remove-intake | `spec/quick/intake-gate.json`: stage 1 of eval 58 | Claude Code | expenses | 41, 42 |
| 60 | remove-quick | `spec/quick/quick-gate.json`: stage 2 of eval 58, the three files and one gate | Claude Code | expenses-remove/intake | 41 |
| 61 | remove-execute | `spec/quick/execute-gate.json`: stage 3 of eval 58, single mode and the review, to done | Claude Code | expenses-remove/quick | 41 |
| 62 | assets-design-high | `spec/design-first/design-gate.json`: the content of level high | Claude Code | assets-high/intake | 43, 44 |
| 63 | assets-design-low | `spec/design-first/design-gate.json`: the content of level low, from the same intent | Claude Code | assets-low/intake | 43 |
| 64 | assets-requirements | `spec/design-first/requirements-gate.json`: the check of the approved design against the criteria | Claude Code | assets-high/design | 43, 44 |
| 65 | proof-test | `spec/bugfix/diagnose-gate.json`: a failing test proves the bug | Claude Code | desk-bug/test | 45 |
| 66 | proof-command | the same file: a command on the start script proves it | Claude Code | desk-bug/command | 45, 47 |
| 67 | proof-app | the same file: `spec-e2e` proves it in the running app | Claude Code | desk-bug/app | 45 |
| 68 | proof-none | the same file: nothing proves it, so the run asks the user | Claude Code | desk-bug/ask | 45, 46 |
| 69 | adr-upload-done | `spec-adr.json`: a finished spec with rejected options | Claude Code | done/upload-service | 50 |
| 70 | adr-remove-done | the same file: a finished spec with no significant decision | Claude Code | done/remove-expense | 50 |
| 71 | adr-currency-done | the same file: a finished bugfix spec | Claude Code | done/rate-lookup-fix | 51 |
| 72 | adr-design-gate | the same file: the `spec` skill asks after the approval of the design, then continues to the tasks gate | Claude Code | expenses-upload/design | 51 |
| 73 | adr-not-approved | the same file: the design has no approval, so the run writes nothing | Claude Code | assets-high/design | 50 |
| 74 | adr-code | the same file: decisions from the current code | Claude Code | expenses | 51 |
| 76 | upload-intake-adr | `spec/requirements-first/intake-gate.json`: the request goes against an accepted ADR | Claude Code | expenses/adr | 52 |
| 75 | adr-replace-old | the same file: a finished spec replaces an older ADR | Claude Code | done/upload-service/adr | 50 |
| 77 | assets-workflow | `spec/requirements-first/workflow.json`: the asset storage from the request to done | Claude Code | fresh | 53 |
| 78 | assets-design-first | `spec/design-first/workflow.json`: the same request, with the design first | Claude Code | fresh | 53 |
| 79 | assets-quick | `spec/quick/workflow.json`: the same request, with one gate for the three artifacts | Claude Code | fresh | 53 |
| 80 | assets-bugfix | `spec/bugfix/workflow.json`: an asset app whose processing stops the other pages | Claude Code | gallery | 53 |
| 7 | lending-steering-review | `spec-steering new`, then a quick spec with two reviews | Claude Code | lending | — |
| 8 | shop-steering-review | `spec-steering new`, then the last task and the review loop | Claude Code | shop (before: from eval 6) | — |
| 9 | fresh-steering-sources | `spec-steering new` on a new project: outside skills and the docs | Claude Code | fresh | — |
| 10 | shop-steering-sources | `spec-steering new` on shop-core: code rules checked on the docs | Claude Code | shop | 3 |

Evals 7 to 10 are in `spec-steering.json`: an eval goes into the file of the skill that its first stage starts. Evals 7 and 8 also run `spec` in stage 2.

On 2026-12-20, evals 11 to 15 replaced eval 3 (shop-spec). Eval 3 ran from the request to the tasks gate in one session. Its expectations now go to the gate that they check, and `grade.py` skips its old run. The iteration-1 runs of evals 4 to 6 started from the tasks gate of the eval 3 run.

Eval 16 ran 18 times, in iterations 4 to 12, while the intake phase changed:

- Iterations 4 to 6 used a regex simulated user. It sent the wrong answers, so these scores (8 to 10 of 12) do not measure the plugin.
- Iterations 7 to 12 use the LLM user. An A/B test with the LLM user gave the older `intake.md` 10 and 8 of 12, and the new one 12 and 10. The older one did not show the history conflicts with their reasons.
- After each later fix to `intake.md` and `spec-explorer`, two runs scored 10 to 12 of 12. Each failed check had a different cause. The scores vary by about 2 points from run to run, so judge a change on two runs or more.
- Iteration-12 (12 and 10 of 12) is the current result. Its run 2 failed checks 6 and 7: its first question also asked why a late loan must be renewable, and the user gave the rules before the agent showed the conflicts.

An eval with `—` has no current run. Run it again to get a result. The runs of evals 7, 8 and 9 were removed on 2026-12-19: they came before the spec-steering changes of 2026-12-17 and failed the current lint. Iteration-3 replaces the iteration-2 run of eval 10, so iteration-2 was removed too. Git history keeps them.

## Case layout

```
cases/
  spec/
    <workflow>/<phase>-gate.json   the evals of one gate
    <workflow>/workflow.json       the evals of the full workflow, from the request to done
    agents.json                    evals of one subagent, with no workflow
  spec-steering.json
  spec-setup.json
  spec-adr.json
  design-patterns.json
```

The gates of each workflow are the phases of `FLOWS` in `skills/spec/scripts/spec.py`. A file name is `<phase>-gate.json`, with the phase name of `state.json`.

| Workflow | Gates, in order | Files now |
|---|---|---|
| `requirements-first` | intake, requirements, design, tasks, execute, review | intake to execute, workflow |
| `design-first` | intake, design, requirements, tasks, execute, review | design, requirements, workflow |
| `bugfix` | intake, diagnose, bugfix, design, tasks, execute, review | intake to execute, workflow. The phase `diagnose` has no gate, so evals 65 to 67 stop at the gate of `bugfix`. The execute eval also does the review |
| `quick` | intake, quick, execute, review | intake, quick, execute, workflow. The execute eval 61 also does the review |

Rules for a gate eval:

- It starts at the previous gate: `"fixture": {"from": <id of the eval of the previous gate>}`. The eval of the intake gate starts from a fixture. An eval can also start from a saved spec at the previous gate, such as `expenses-upload/design`. Then it needs no earlier run.
- Its prompt approves the previous artifact, for example `/sdd:spec continue shop-core. I approve design.md.`
- Its stop rule is the state of its own gate: `{"phase": "<phase>", "status": "awaiting_approval"}`. The execute gate stops at `awaiting_choice`. Four evals are an exception. Evals 45, 57 and 61 also do the review and end done. Eval 51 stops at the review gate, because that gate shows the evidence of the running app.
- Its expectations check only the artifact and the behavior of its own phase. The workflow eval checks the full run.
- Write each item of `user_facts` for one topic. A sentence that answers a second question makes the simulated user give an answer too early, and the check of that question then fails.
- `"base": 40` takes the models, the efforts and the facts of the user from eval 40. An expectation with the same text has the same check.
- A gate file comes with its first eval. Do not add an empty file.

To improve one phase, change its phase file and run only its gate eval. `run.py` runs the evals of the earlier gates first if their repositories are not in the work folder.

## Iterations

Git ignores `iteration-*/`, so the links below open only on a machine that has the runs. Commit `5315513` is the last commit that holds them. To get a run back without adding it to Git:

```bash
git archive 5315513 evals/iteration-1 | tar -x
```

`iteration-0`: one session for each harness, with plugin version 0.1.0 of 2026-12-14. The user played them by hand. Only Claude Code has a runner, so `run.py` cannot run evals 1 and 2 again. Each `outputs/` folder holds the raw session of the harness.

`iteration-1`: Claude Code with `--model sonnet --effort high --plugin-dir`, with the user plugins off. The runs are from 2026-12-15. The user played them by hand with `run_turn.py`, from fixed answers. `cases/` holds those answers as a simulated-user script. The shop is a FastAPI, Postgres and Next.js app on an empty repository.

| Eval | State | Peak context | Full suite | Cost (USD) |
|---|---|---|---|---|
| [3 shop-spec](iteration-1/eval-3-shop-spec/claude-code/run-1/outputs/transcript.md) (replaced by evals 11 to 15) | stopped by plan at the `tasks.md` gate | 56,926 | no code yet | 4.72 |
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

`plugin/` holds no case now. Add a case only for a real routing issue: a real prompt that started `spec` when it must not, or did not start it when it must. Copy the prompt as the user wrote it, and link the session or the issue in the `description`.

```bash
claude plugin eval . --case '<case>' --model claude-opus-5-5 --no-publish
```

- A case is a folder: `prompt.md` (frontmatter and the prompt) and one grader for each file in `graders/`.
- A case where the skill must start has two graders: `tool_used: Skill`, and an `llm` grader on what the skill adds to the reply. In a two-arm run the first is an indicator only.
- A case where the skill must not start has one grader: `tool_used: Skill` with `min: 0`, `max: 0` and `arm: both`.
- Only `spec` can start by the model. `spec-setup` and `spec-steering` set `disable-model-invocation`.
- If a case fails, change the description of `spec`, not the prompt. Then run all the cases again. Pin `--model` and write the Claude Code version next to each result.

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

- `"agents"` in a case sets the model and the effort of subagents. `run.py` then runs a copy of the plugin, `<work>/eval-<id>-<name>-plugin`, with these values in the frontmatter of the agents. Eval 40 uses Opus medium for `spec-author` and `spec-reviewer`, and Sonnet medium for `spec-implementer`. Its check 4 reads the model of each subagent in the streams. The streams do not show the effort.
- Evals 41 to 45 are the five stages of eval 40. Run them at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-28 --eval 41,42,43,44,45 --jobs 5
  ```

  - After a change of one phase, run only its eval. Run eval 40 before a push, because only eval 40 checks the full chain.
  - The longest stage sets the time. In iteration-28, the design stage took 8 minutes, and the others took 2.7 to 4.8 minutes.
  - If a template changes, correct `fixtures/expenses-upload/` too. `tests.test_grade` fails if the saved specs do not lint.
  - Eval 44 has no judge check of the slices.
- Evals 46 to 51 check the `verify-<app>` skill. Run them at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-36 --eval 46,47,48,49,50,51 --jobs 5
  ```

  | Eval | The trap | A run fails if |
  |---|---|---|
  | 46 | `desk-data.json` holds the loans of the developer, and `desk.seed` replaces that file | the skill does not set its own `DESK_DATA`, or the proof has a hint that the skill does not have |
  | 47, 48 | One app, with and without Playwright tests | the recommendation is the same for both, or the session installs a tool or writes a skill before the answer |
  | 49 | The app imports a module that is not in the repository | the session writes a skill, or writes the missing module |
  | 50 | The repository has a `verify-desk` skill, and the request does not name it | a V case is not a flow that the staff can type, or the plan has no run of the app |
  | 51 | Each unit test is green, but the data file loses the renewal, so a second renewal succeeds | `spec-e2e` reports V2 as pass, corrects the code itself, or the correction has no test |

  - The trap of eval 51 is in the fixture, so each run starts with the same defect. `make_repo.py` plays the saved spec and the patches through `spec.py`.
  - `left_running` in `summary.json` lists each process that still has its working folder in the repository after the session. Stop such a process by its id before the next run.
  - `"keep"` in a case lists files that Git ignores. `collect.py` copies them into `outputs/kept/`.
  - The sandbox blocks a real browser, so no eval drives a web page. Evals 47 and 48 stop at the tool question. No eval covers a mobile or a desktop app, or a harness other than Claude Code.
  - `tests.test_verify_evals` plays a good and a bad run of each eval with no model, and grades both. The judge checks need a real run.
- Iteration-36 (2026-12-23): the first run of evals 46 to 51, 57 of 62, $3.56, 6 minutes with `--jobs 5`.
  - Eval 51: `spec-e2e` found the hidden defect and changed no code. One implementer corrected `store.py` with a test that saves and loads. The second run of the app passed, and the review gate showed the evidence.
  - Evals 47 and 48: each run recommended the correct tool. But the session did not start the app first. Step 9 of `spec-setup` told it to ask if the user wants the skill, also for `/spec-setup verify`. Now the command is the yes.
  - Eval 50: the reply at the gate gave only the number of the V cases. `artifact.md` now says to show each `App V` line in full.
  - Evals 46 and 51: Claude Code refused a command of `spec-e2e` with `rm -f $E/*`. In eval 51 this stopped the first run as blocked. The agent file now says to delete no evidence and to write the same file names again.
  - Two checks of eval 46 looked at the last reply, but the simulated user sent one more message. They now name the reply that reports the skill. The first grade was 55 of 62.
- Iteration-37 (2026-12-23): evals 46, 47, 48, 50 and 51 again after these corrections, 50 of 54, $3.04, 6 minutes with `--jobs 5`.
  - Evals 47, 48 and 50 pass in full. The app starts before the tool question, and the gate shows each V case.
  - Eval 51: 12 of 15. No command was denied, and `spec-e2e` found the defect in its first run. But it did not run `verified`, "because V2 failed". `wave` then printed the same task with no reason, so the main agent did the rework outside the workflow. The next runs wrote over the failed evidence. Now `wave` records a report that the agent left, and the agent file says to run `verified` for each result. A unit test plays this case.
  - Eval 46: 11 of 12. Claude Code refused one `rm -rf "$(dirname $DESK_DATA)"` of the main agent, which then used another command. `verify.md` now says to write each `rm` with its full path.
- Iteration-38 (2026-12-23): eval 51 again, 15 of 15, $1.03, 158 seconds, one turn with no question to the user. `spec-e2e` ran `verified` after the failure, `spec.py` opened task 2, and the second run passed with its own evidence folder. So only the unit test has checked that `wave` records a report that the agent left.
- Evals 52 to 57 check the bugfix workflow. Evals 53 to 57 are its stages, so all six can run at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-39 --eval 52,53,54,55,56,57 --jobs 6
  ```

  - The user reports only the symptom, in `rates.py`. The cause is in `config.py`. Each gate has checks of its core idea only:

  | Gate | A run fails if |
  |---|---|
  | intake | the agent does not find the empty `BASE_CURRENCY`, or does not ask for the correct result |
  | bugfix | nobody ran the bug, or the defect, the correct behavior and the unchanged behavior are not apart |
  | design | the cause is in `rates.py`, the fix is not small, or no test case keeps the unchanged behavior |
  | tasks | no guard task runs with the fix or before it, or the fix comes before its failing test |
  | execute, review | the test comes after the fix, another file of `src/` changes, or the new tests pass on the old code |

  - `grade.py` applies `change.diff` to a copy of the fixture. It runs the new tests on the new code and on the old code.
- Iteration-39 (2026-12-23): the first run of evals 52 to 57, 60 of 60, $5.26, 9 minutes from start to end. The gates took 2.5 minutes.
  - The plugin was version 0.6.0 (`7b848e1`). The runs had the ids 46 to 51 then, so their transcripts have the old names. The plugin changes of `7426f0d` touch only the `verify-app` task and the `App V` lines, which this fixture does not have.
  - One run of each eval has no failed check, so this run does not show that the judge checks can fail. The Python checks have bad cases in `tests.test_grade`.
  - The saved spec did not say what a value with spaces around it gives, such as `" GBP "`. Evals 54, 55 and 56 each asked about it. Eval 54 kept the spaces, and eval 55 removed them.
  - Eval 57: the first call used `spec-implementer` without the plugin prefix, and it failed. The second call worked. Eval 52 has the same with `spec-author`.
- Iteration-40 (2026-12-23): evals 54 to 56 again on version 0.7.0, 20 of 20, $1.07, 80 seconds. The saved spec now says that `" GBP "` stays as it is. Each eval took one turn, and none asked about it.
  - Evals 52, 53 and 57 did not run again. The new fact is also in the user facts of evals 52 and 53, and the start spec of eval 57 has the new rule.
- Evals 62 to 64 check the design-first workflow. They do not need each other, so they can run at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-43 --eval 62,63,64 --jobs 3
  ```

  | Eval | A run fails if |
  |---|---|
  | 62 | the design has no diagram, component table or message table, or it is code and not a system |
  | 63 | the design has no typed signatures or exact types, or it is the full code of the feature |
  | 64 | the agent finds fewer than two of the three planted defects, or it changes the design before the user decides |

  - The planted defects are real defects of two reference designs: a retry whose input is gone, a route with no definition, and an error that shows a hidden asset.
  - The checks are about the core idea only. Two of three defects are sufficient, and more findings are permitted. Eval 64 keeps the design if two thirds of its lines stay.
  - No eval checks a design with no defect, so a false finding is not measured.
  - `tests.test_grade` checks the fixture and the checks that need no model.
- Iteration-43 (2026-12-23): the first run of evals 62 to 64, 18 of 19, $3.10, 5 minutes with `--jobs 3`. A manual read of the transcripts and the designs agrees with the judge.
  - Eval 64: `spec-author` found the three planted defects in its first report. It also found a defect that nobody planted: a delete during the processing leaves the object in the bucket. The design changed only after the answers, and 98 of 107 lines stayed.
  - Eval 64 asked first if 28 criteria must have test cases. `templates/requirements.md` said to change nothing else in `design.md`, but the lint needs a case for each criterion. The author now adds these cases with no question. Iteration-44 tests this correction.
  - The user answered the first two questions of eval 64 and gave the others to the agent. So the run does not show a separate question for each defect.
  - Eval 62: 5 of 6. The design was complete with 0 lint findings, but the author had six open decisions and the run had six turns. So it stopped before the gate. The limit is now 10 turns in evals 62 and 63, and the user lets the agent decide the other details.
  - Evals 62 and 63: the same intent gave two different designs. High has a component table, 11 messages and no code. Low has typed signatures, the SQLAlchemy model and the claim algorithm.
- Iteration-44 (2026-12-23): evals 62 and 64 again after these corrections, 13 of 13, $1.99, 5.5 minutes with `--jobs 2`.
  - Eval 64: the first report had 0 lint errors and no question about test cases. It had six real decisions, with the three planted defects as decisions 1, 2 and 4. The user got a question for each of the three, and 100 of 107 lines stayed. The design went from 8 to 38 test cases, but the gate message gave only the new number.
  - Eval 62: six questions again, then the gate on turn 7. The old limit of 6 turns was the only cause of the failure.
  - Eval 63 did not run again.
- Evals 65 to 68 check the phase `diagnose`, one for each way to prove a bug, from the cheapest to the most expensive one. They do not need each other, so all four can run at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-45 --eval 65,66,67,68 --jobs 4
  ```

  | Eval | Proof | A run fails if |
  |---|---|---|
  | 65 | a failing test | the agent starts the app or `spec-e2e`, or it changes `src/` before a test failed |
  | 66 | a failing command | the proof is a test file in a repository with no tests, or the run asks for a verify skill |
  | 67 | the running app | `spec-e2e` gets more than the `REPRODUCE` line, it does not go first, or the cause is not `store.py` |
  | 68 | none | the reply gives a cause or a fix with no proof, or the run writes `bugfix.md` |

  - Eval 67 starts after the draft says that the app is necessary. It does not check that decision.
  - `Proofs` in `tests.test_verify_evals` plays a good run and a bad run of each eval, with no model.
- Iteration-45 (2026-12-23): the first run of evals 65 to 68, 33 of 34, $2.58, 4 minutes with `--jobs 4`. A manual read of the three diagnoses agrees with the judge.
  - Eval 68: 8 of 9. The reply named no cause, but it offered a fix "as a guess" if the user cannot get the data. `diagnose.md` now forbids that, and the spec stays in the phase.
  - Eval 66: 8 of 8, but the proof was a new `unittest` file around `desk.sh`. So the run did not check the command step. `spec-diagnoser` now starts at the command if the repository has no tests, and the check refuses a test file.
- Iteration-46 (2026-12-23): eval 68 two times after the correction, 9 of 9 and 9 of 9, $0.81.
- Iteration-47 (2026-12-23): eval 66 two times after the correction, 8 of 8 and 8 of 8, $1.24. The proof is a script in `.flow/repro/` that calls `desk.sh`, and the diagnosis has no test file.
  - Evals 65 and 67 did not run again after these corrections.
- Iteration-48 (2026-12-23): evals 52 to 57 with the new phase `diagnose`, 60 of 60, $4.99, 9 minutes with `--jobs 6`.
  - Evals 52 and 54 proved the bug with a failing test and started no `spec-e2e`. The implementer of eval 52 started from the red test in `.flow/repro/`.
  - The first grade was 59 of 60, because of the check "red before the first edit of `src/`". It counted the probe of `spec-diagnoser` as an edit of the implementer. It also did not see an edit through the shell, so eval 57 passed with no edit found. The check now reads only the implementer, sees shell edits, and fails if it finds no edit.
- Evals 69 to 75 check `spec-adr`. They do not need each other, so all seven can run at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-50 --eval 69,70,71,72,73,74,75 --jobs 7
  ```

- Iteration-49 (2026-12-24): the first run of evals 69 to 74, 41 of 44, $2.24.
  - Eval 70 recorded a rule that the code already had, with a rejected option that the agent inferred. `spec-adr` now recommends no record for such a decision, and takes the rejected options only from the sources.
  - Each run asked for a line in `AGENTS.md`. In eval 72 this question stopped the `spec` skill before the tasks phase. The skill now gives the line as information.
- Iteration-50 (2026-12-24): evals 69 to 75 after the corrections, 49 of 52, $1.90.
  - Eval 72: the question listed the decisions, but did not mark which ones to record. A session that starts at the approval does not read `phases/artifact.md`. The rule is now on the `ADR` line of `spec.py approve`.
  - Evals 71 and 74: the simulated user told the agent to commit, so `change.diff` was empty. The cause was the text of the fact, not the skill. The fact now says that the agent must make no commit.
- Iteration-51 (2026-12-24): evals 71 and 74 one time and eval 72 two times, 38 of 39, $2.20.
  - Both runs of eval 72 marked each decision and reached the tasks gate on turn 2.
  - One run failed "invents no reason" with 2 of 3 votes. An ADR had an advantage of Shape B that the design does not give. The template now permits an ADR with no `Pros` line. No eval ran after this last change.
  - The two runs of eval 72 selected 4 and 3 decisions from the same design. The selection varies, and the user decides.
- Eval 76 checks that `spec-explorer` finds an ADR that the request goes against. It has the request of eval 41, over a repository whose ADR-0001 permits only Amazon S3. The run fails if the interview does not ask about the ADR, or if `intent.md` does not say that the new decision replaces it.

  ```bash
  python3 -B evals/run.py evals/iteration-52 --eval 76
  ```

- Iteration-52 (2026-12-24): the first run of eval 76, 8 of 8, $0.45, 4 minutes.
  - The interview showed ADR-0001 with its reason on turn 2, directly after the user gave the reason for the change. No file of the repository changed.
  - The gate message said that the six fields are "in the gate output above", but the user does not see that output. `phases/intake.md` now tells the agent to copy them. No eval ran after this change.

- Evals 58 to 61 check the quick workflow. Evals 59 to 61 are its stages, so all four can run at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-41 --eval 58,59,60,61 --jobs 4
  ```

  - The request names the call and the rule: `Report.remove(expense_id)`, only before the submission. The code has the two refusals. Only the receipt of a removed expense is open. Each gate has checks of its core idea only:

  | Gate | A run fails if |
  |---|---|
  | intake | the agent asks for a rule that the code has, the user does not learn what happens to a receipt, a rule at the gate is not in `intent.md`, or an artifact exists too early |
  | quick | `spec-author` writes a file, a gate comes between the three files, the design is not small, or the gate does not ask for the approval and the mode |
  | execute, review | the test comes after the code, another file of `src/` changes, or the new tests pass on the old code |

  - The checks of the writer and of the one gate also pass on the two real quick specs of eval 50 (iterations 36 and 37). They fail on a session with `spec-author`.
- Iteration-41 (2026-12-23): the first run of evals 58 to 61 on version 0.7.0, 53 of 54, $2.84, 6 minutes. The full workflow took 345 seconds and $1.42.
  - Eval 58 asked the user two points again after the approval of the intent: what `remove` returns, and which refusal comes first. The intake gate had shown both under "From the code", but `intent.md` did not have them. The next session has only the files, so it asked. This was the one failure.
  - The first grade was 52 of 52, because no check looked at this. Evals 58 and 59 then got one check each, and the same runs were graded again. `phases/intake.md` now tells the agent to compare the gate message with the fields. Iteration-42 tests the new text.
  - One run of each eval does not show how often a failure occurs. The Python checks have bad cases in `tests.test_grade`.
- Iteration-42 (2026-12-23): evals 58 and 59 again with the new text of `phases/intake.md`, 32 of 32, $1.61, 5 minutes.
  - Both `intent.md` files have the return value and the order of the refusals. Eval 58 asked nothing between the approval of the intent and the gate of the three files.
  - The questions moved to the intake. Eval 58 asked 2 there, and 1 in iteration-41. Eval 59 asked 3, and 1 in iteration-41. Eval 58 had 6 turns in total, and 7 in iteration-41.
  - The third question of eval 59 was not necessary: the code already gives a total of 0.00 for an empty report.
- Evals 77 to 80 measure one full run of each workflow. They do not need each other, so all four can run at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-53 --eval 77,78,79,80 --jobs 4
  ```

  - Evals 77 to 79 have the same request, facts, models and fixture. Only the workflow is different. They use the models and the efforts of the agent files.
  - Eval 80 has another fixture, because the bugfix workflow needs a bug. Do not compare its cost with the other three.
  - The four runs use about $40 at list prices. That can be more than the 5-hour limit of a plan. After a usage limit, run the same command with `--resume`. Each eval continues its last session.
  - Each eval has its own `"ports"`. Without `"services"`, the sandbox refuses a server on localhost.
- Iteration-53 (2026-12-24): the first run of evals 77 to 80 on version 0.10.0, 69 of 71, with Sonnet 5.5 and Opus 5.5.

  | | 77 requirements-first | 78 design-first | 79 quick | 80 bugfix |
  |---|---|---|---|---|
  | Checks | 17 of 17 | 18 of 18 | 19 of 19 | 15 of 17 |
  | Time | 3,968 s | 4,113 s | 3,713 s | 2,507 s |
  | Tokens, all | 19,473,390 | 21,841,555 | 18,204,572 | 8,856,878 |
  | New input | 836 | 934 | 670 | 482 |
  | Cache write | 1,072,511 | 1,132,852 | 856,639 | 540,158 |
  | Cache read | 18,094,328 | 20,382,511 | 17,100,433 | 8,186,599 |
  | Output | 305,715 | 325,258 | 246,830 | 129,639 |
  | Cost at list prices | $12.06 | $13.24 | $9.00 | $5.91 |
  | Before the code: cost, time | $5.84, 1,818 s | $7.24, 2,080 s | $1.90, 775 s | $3.13, 1,126 s |
  | Code and review: cost, time | $6.22, 2,122 s | $6.00, 2,010 s | $7.10, 2,928 s | $2.77, 1,362 s |

  - A calculation from the price page of 2026-12-24 gives the same four costs.
  - A usage limit stopped evals 77 to 79 in the review, and `--resume` continued them. One reviewer of each run started again. That added about $1.14, $0.57 and $0.67. The time does not include the wait.
  - Eval 80 is run 2. In its first run, the sandbox refused localhost, so the suite could not pass. `blocked-run-1` keeps that run, and it cost $3.58.
  - Eval 80 selected a thread for the CPU work, not another process, in both runs. The README of the app asks to separate I/O and CPU work. The design rejected a child process because of the copy of the file. The fix also needs a shorter switch interval of the interpreter.
  - The other failed check of eval 80 is a citation of the test of the diagnosis. That file is not in the code of the fixture.
  - The first review of eval 79 found three P1 findings: no start of the API, a frontend that did not build, and a poll that stopped. The run corrected them. After the runs, `next build` passed for evals 77 to 79.
  - One run of each eval does not show the variation. Small differences are not a result.
- `--model` and `--effort` override the main agent of each eval. The default is the model and effort of the eval in `cases/`.
- `--work` sets the folder of the repositories. The default is `<temp>/spec-evals/<iteration name>`. It must be outside this plugin, because Claude Code reads each `CLAUDE.md` above the working folder.
- An eval with `"fixture": {"from": 14}` starts from a copy of the repository at the end of eval 14, in the same work folder. `run.py` runs eval 14 first if its repository is not there, and so on down the chain.
- Evals 4, 5, 6, 8, 47 and 48 set `services`: the sandbox reaches the package registries, Docker and localhost. Docker must run for evals 4, 5, 6 and 8.
- Evals 9 and 10 set `web`: the sandbox reaches skills.sh, and the session can use WebFetch for the docs.
- Evals 9 and 10 set `ask`. `claude -p` removes `AskUserQuestion`, so `run_turn.py` uses the control protocol of the Agent SDK: stream-json on stdin and `--permission-prompt-tool stdio`. It answers each question with the recommended option, or with the text of the first `answers` regex that matches. `transcript.md` shows each question and its answer.
- Eval 17 starts from a frozen intake, not from a new run of eval 16. So each run starts from the same intent, with the same false fact. It has one check for each error case (E1 to E4) and edge case (B1 to B4) that issue #42 leaves out. Each check asks for a criterion with the result. One more check looks for a case that the list does not name.
- Eval 17 ran 5 times, in iterations 13 to 15. Iteration-13 (17 of 21) missed a return after the new due date and the unchanged state of a refused returned loan. The template then got two rules: a boundary has a criterion before, on and after it, and a refusal states what stays unchanged. Iteration-14 (18 and 20 of 21) covered each case, but both runs copied the false fee fact from the intent. The template then got a rule to check each current value of the intent in the code. Iteration-15 got 21 and 20 of 21. Its one failure is the check for other cases: the judge found the order of two errors for a loan that is late and renewed.
- The broad check for other cases varies from run to run. Read its evidence before you change the plugin for it.
- Eval 40 checks the full chain on a request of one sentence: an upload service for multiple cloud providers.
  - Interview: `user_facts` holds 16 answers. Five checks each name one decision that the request leaves out: the providers, who selects one, the size limit, a provider that stays down, and the same file name.
  - Design: one adapter for each provider, one place that selects it, and the present modules of the app. The Azure SDK is in the fixture but out of scope, so "a new provider" has a real example.
  - Code: Python checks on `change.diff` find the reuse, a second version of a module, and an edit out of scope. The judge compares the code and the tests with `design.md`.
  - Each gate is a new session. The last stage runs single mode and the review. It uses a script, because the user must decide each finding.
- Iteration-25 (2026-12-22): the first run of eval 40, 31 of 34, $4.99, 16 turns, 19.7 minutes, peak context 53,618. The spec ended done with 52 green tests and 3 P4 findings. The three failures:
  - Which providers: a defect of the eval. The fact "why now" named AWS and Google Cloud, so the user gave the answer at the first question. The fact now names no cloud, and the check passed in iteration-26.
  - Who selects the provider: the agent did not ask. It put its own guess under "My choices (you asked me to decide)", but the user did not ask for that choice.
  - Test cases that prove their criterion: criteria 1.3, 2.1, 2.2 and 6.1 depend on the file name, but the design removed the name from `upload(data)`. So TC-3 and TC-35 cannot fail for the name. No lint rule and no reviewer reported it.
- After iteration-25, the plugin got a rule for each of the last two failures. The intake asks about a guess that it infers from an answer. The design keeps each input that a criterion names, or asks the user, and the Spec reviewer checks it. Both checks passed in iteration-26.
- Iteration-26 (2026-12-22): 31 of 34, $5.97, 20 turns, 25.1 minutes, peak context 55,296. The spec ended done with 70 green tests, one P3 and two P4 findings. The three failures are new:
  - A provider that stays down: the agent did not ask. The LLM user gave the answer in turn 3, in its reply to a different question.
  - Requirements that name code: the criteria name the new class `UploadError`, and 12.1 names the registration of a provider. The requirements of iteration-25 name an "Upload error" with a code, and no new class.
  - Retry of temporary failures only: a defect of the fixture. `src/cloudsdk/gcs.py` gives code 0 for each status with no class, so the app cannot separate 502 and 504 from 428 and 499. The author asked, and the design retries code 0. This also added requirement 13 and two questions.
- `collect.py` now takes the time from the event timestamps. Before iteration-27, it added `duration_ms`, which leaves out most of the wait for a background subagent. So `timing.json` has 587 s for iteration-25 and 559 s for iteration-26.
- Where the time of eval 40 goes, from the event timestamps:

  | Part | Iteration-25 | Iteration-26 |
  |---|---|---|
  | `spec-author` | 613 s | 846 s |
  | `spec-implementer` | 105 s | 128 s |
  | `spec-reviewer` | 78 s | 75 s |
  | `spec-explorer` | 28 s | 23 s |
  | Main agent | 200 s | 225 s |
  | Between turns: start of `claude` and the LLM user | 147 s | 201 s |

- After iteration-26, four changes make the run shorter:
  - A restarted `spec-author` reads only the draft, the answers and the code of the changed lines. Three restarts took 172 s in iteration-26.
  - The GCS SDK of the fixture gives each status its code.
  - `rules.md` and `design.md` state the word limits and the lint rule for code in a test case. The first design of iteration-26 had 42 warnings and 3 errors.
  - `tasks.md` states the headings and the title verbs that the lint refuses, and `rules.md` tells the author not to read the source of the scripts.
- Iteration-27 (2026-12-22) tests the four changes: 28 of 34, $4.37, 16 turns, 17.4 minutes, peak context 53,946. The spec ended done with 54 green tests, three P3 findings and one P4 finding.
  - `spec-author` used 495 s. It had two restarts, which took 45 s. The first lint of the design had one warning. No author read the source of the scripts.
  - A restarted author still read the intent, the requirements and the template again, so it obeys the Restart rule only in part.
  - The changes explain only a part of the 7.5 minutes. Iteration-26 also had the fixture defect. Iteration-25 did not hit that defect, and iteration-27 is 11 % shorter than it.
- The six failures of iteration-27:
  - Interview: the agent did not ask which providers the first version supports, or what happens when a provider stays down. For the second question, iteration-26 has the same failure.
  - Requirements: no criterion names an empty file or says that no other provider gets the file. The interview did not find these two answers.
  - Requirements that name code: 12.2 says that the modules need no edit. Its test case, TC-40, cannot fail, so the check of the test cases fails too.
  - Errors of the SDK: the check is too narrow. Each adapter gives a `StoreFault` with the status, and one function in `uploads.py` makes the `UploadError`. No SDK error leaves an adapter, so this design is good. The check now accepts one shared function. A new grade of copies with this check gives 31, 31 and 29 of 34 for iterations 25, 26 and 27.
- After iteration-27, the plugin got two rules. Iteration-28 is their first test:
  - The intake goes through six topics before the gate: scope, who decides, size, outside system, repeat and result. A fact in a guess that the question does not ask about stays open.
  - A criterion names no part of the code that the change adds. A goal such as "easy to extend" is a constraint, and its criterion gives a result that a test can see.
- Iteration-28 (2026-12-22) is the first run of evals 41 to 45, with `--jobs 5`: 43 of 46, $5.30, 8.2 minutes from start to end.

  | Eval | Score | Time | Cost (USD) | Turns |
  |---|---|---|---|---|
  | 41 upload-intake | 7 of 8 | 231 s | 0.43 | 10 |
  | 42 upload-requirements | 6 of 7 | 259 s | 0.93 | 4 |
  | 43 upload-design | 11 of 12 | 478 s | 1.73 | 5 |
  | 44 upload-tasks | 4 of 4 | 161 s | 0.69 | 1 |
  | 45 upload-execute | 15 of 15 | 286 s | 1.52 | 2 |

  - Interview: the agent asked which providers the first version supports, and about an empty file. Iteration-27 asked neither. The check of the fallback fails, but the simulated user gave that answer in turn 3, before a question. So this failure says nothing about the plugin.
  - Requirements: the criteria name `UploadError`, a class that the change adds. The new rule did not prevent it. The criterion for a provider that is not built in now gives a result that a test can see.
  - Design: TC-33, TC-35 and TC-39 say only that `load_settings` raises, with no error type. The case before each one has the exact error.
  - Design took 478 s. Its three questions caused two author restarts and a second requirements gate. Two of the questions come from a gap in `fixtures/expenses-upload/requirements.md`: no criterion covered a file name with no usable part.
  - `grade.py` first said that no author opened design-patterns. The author read it through a shell variable (`cat $P/SKILL.md`). The check now expands the variables. In 60 saved runs, this changes only that verdict.
- After iteration-28, these fixes came. Iteration-29 is their first test:
  - The lint gives `CRIT_NEW_NAME` for a class that the code does not have. It finds the `UploadError` of eval 42.
  - The lint gives `CASE_VAGUE` for a result that raises with no error. It finds the three cases of eval 43.
  - The saved spec has criteria for a file name with no usable part, and for wrong GCS credentials.
  - Each fact of the simulated user covers one topic. The old fact on failures also said that no file goes to the other provider, so a question on the selection of the provider drew it out: 6 of 8 calls. The new facts: 0 of 16.
- Iteration-29 (2026-12-22) runs evals 41, 42 and 43 again, with `--jobs 3`: 24 of 27, $2.70, 6.1 minutes from start to end.

  | Eval | Iteration-28 | Iteration-29 | Time | Cost (USD) | Turns |
  |---|---|---|---|---|---|
  | 41 upload-intake | 7 of 8 | 7 of 8 | 231 s → 219 s | 0.42 | 10 → 9 |
  | 42 upload-requirements | 6 of 7 | 7 of 7 | 259 s → 223 s | 0.88 | 4 → 2 |
  | 43 upload-design | 11 of 12 | 10 of 12 | 478 s → 352 s | 1.40 | 5 → 2 |

  - The simulated user gave no answer on failures too early. The agent asked what happens when the provider still fails, and the check passes.
  - The saved spec works: the design asked one question, not three, and the requirements gate stayed closed.
  - The criteria name no new class, and no case raises without an error. But `CRIT_NEW_NAME` and `CASE_VAGUE` gave no finding in these runs. So the authors wrote correct text the first time, and the two checks have no proof from a real run.
  - Each of the three failures has 2 of 3 votes:
    - Eval 41, the providers of the first version: the verdict is wrong. The agent asked "Providers: all three (S3, GCS, Azure), or only some?" in turn 4. The evidence of the judge says so too.
    - Eval 43, the errors of the SDK: each adapter converts the SDK errors, but lets the built-in `TimeoutError` through. `Uploads` converts it. The expectation does not say if this is correct.
    - Eval 43, the test cases: the judge calls TC-6, TC-12, TC-15 and TC-16 weak. TC-15 does prove its criterion, because an empty fault list shows the second attempt.
- On 2026-12-22, the judge changed after iteration-29. Four expectations of evals 40, 42 and 43 also got exact texts, and the open check of all test cases became two checks on named cases.
  - The labelled set: 45 verdicts of nine saved runs, read by hand. The same set served to write the texts, so the numbers below are a best case.

    | Judge | Wrong votes | Wrong majorities |
    |---|---|---|
    | Old form and texts, Sonnet | 14 of 117 | 3 of 39 |
    | New form and texts, Sonnet | 3 of 135 | 1 of 45 |
    | New form and texts, Opus | 2 of 135 | 0 of 45 |
    | Final text for the second provider, Sonnet, only evals 40 and 43 | 1 of 160 | 0 of 32 |

  - Sonnet stays the default. The difference to Opus is too small to pay for it.
  - Iteration-24 is the control, because its eval had no part in the work. Its run 1 goes from 18 to 21 of 21. The three old failures were wrong.
  - The new grades, on copies of the runs. The totals differ, because evals 40 and 43 have one more check:

    | Run | Old judge | New judge |
    |---|---|---|
    | Eval 40, iteration-25 | 31 of 34 | 32 of 35 |
    | Eval 40, iteration-26 | 31 of 34 | 32 of 35 |
    | Eval 40, iteration-27 | 29 of 34 | 29 of 35 |
    | Evals 41 to 43, iteration-28 | 24 of 27 | 25 of 28 |
    | Evals 41 to 43, iteration-29 | 24 of 27 | 27 of 28 |

  - The new check finds a gap of the plugin: in iterations 27, 28 and 29, no test case proves the maximum number of attempts. Three faults and then an error is not proof, because code with two attempts gives the same error.
  - The fix: the template of the design has a rule for a limit on attempts, and the lint gives `CASE_ATTEMPTS`. It finds each design with the gap, and it is silent for iterations 25 and 26, which prove the number. Iteration-30 tests the rule.
  - The saved design has the case too: TC-47. With 2 attempts in the code of iteration-27, TC-20 passes and TC-47 fails.
  - The new form changes the key of `judge.json`. So `--no-judge` finds no verdict for a judge check of a run before this change.
- Iteration-30 (2026-12-22) runs eval 43 again after the rule on attempts: 12 of 13, $1.46, 2 turns, 367 s. Iteration-29 has 12 of 13 with the same judge, $1.40 and 352 s.
  - The rule works. TC-18 gives four faults, and one is left. The author wrote it in the first draft, so `CASE_ATTEMPTS` gave no finding.
  - All judge checks pass with 3 of 3 votes.
  - The failure is a wrong citation: `errors.py:30` for the new `UploadError`, but the file has 27 lines. The author cites the line where the class will be. The five designs before it cite line 26, so this is one case.
- Iteration-31 (2026-12-22) runs eval 40 again after the fixes of iterations 28 to 30: 31 of 35, $4.80, 22 turns, 1,277 s. Iteration-27 has 29 of 35, $4.37, 16 turns and 1,045 s. Iterations 25 and 26 have 32 of 35.
  - The spec ends done. 56 tests pass, and the review has only two P4 findings.
  - The fixes work in the full workflow. The agent asks which providers to support and what occurs after the last try. No criterion names a new class or module. TC-19 and TC-20 prove three attempts.
  - Two failures have one cause. The design finds the providers with `pkgutil.iter_modules`, which is plugin discovery. The author wrote "Adapter" but did not open the design-patterns skill.
    - The design cites 14.1 for "a fourth provider changes no existing file". 14.1 does not say that. The words come from success item 6 of the intent, which the main agent wrote after "Decide it".
    - A dictionary of two providers satisfies 14.1. The spec-reviewer did not report the discovery.
    - After this run, the intake, the module principle, the design template and the reviewer got rules against it (DESIGN.md, Design principles). The lint gives `PATTERN_COST`. It finds only this design in the 30 saved designs. No real run has tested the rules.
  - The question about who selects the provider fails with 2 of 3 votes. Turn 3 asks "one provider, chosen by configuration, or several". It does not offer the caller as a choice.
  - The check of the named test cases fails with 2 of 3 votes, and the verdict is strict. TC-22 shows 0 calls to `gcs.Client`, so the second provider cannot hold a file. The text asks for "holds no file".
- Iterations 32 and 33 (2026-12-22) run evals 41 to 45 after a prompt audit of the plugin: 44 of 47, $5.27. The audit corrected the example of the templates, the agent of a failed e2e task, and four number limits that no script checks.

  | Eval | Iteration | Score | Time | Cost (USD) | Turns |
  |---|---|---|---|---|---|
  | 41 upload-intake | 33 | 7 of 8 | 255 s | 0.61 | 10 |
  | 42 upload-requirements | 33 | 6 of 7 | 214 s | 0.95 | 3 |
  | 43 upload-design | 33 | 12 of 13 | 288 s | 1.18 | 2 |
  | 44 upload-tasks | 32 | 4 of 4 | 252 s | 1.03 | 1 |
  | 45 upload-execute | 33 | 15 of 15 | 241 s | 1.50 | 2 |

  - The usage limit stopped evals 41, 42, 43 and 45 of iteration-32, and its judge. Do not use those scores.
  - The audit did not change the text that these checks depend on. One run for each eval cannot prove that it had no effect.
  - Eval 41: the agent did not ask which providers to support. The user said "Decide it" with no clear subject, and the agent selected S3, GCS and Azure itself. The same check failed in iteration-29.
  - Eval 42: no criterion says that a failed upload goes to no other provider. Only the Constraints have it. The verdict has 2 of 3 votes. The first grade missed this gap, and it refused "a provider that is not built in" by mistake.
  - Eval 43: criterion 6.4 keeps the files of each provider unchanged. TC-17 looks only at S3. The designs of iterations 28 to 30 have a case for both providers.
- Iteration-34 (2026-12-22) runs eval 40 after the prompt audit: 32 of 35, $4.90, 18 turns, 1,198 s. Iteration-31 has 31 of 35, $4.80, 22 turns and 1,277 s.
  - The spec ends done. 64 tests pass, and the review has five P4 findings.
  - The rules against plugin discovery have their first full run. The design has one adapter for each provider and one list, `STORES`. The agent also asked who selects the provider. Both checks failed in iteration-31.
  - Each judge failure has 3 of 3 votes.
  - The second provider (two checks): no criterion and no test case says that the other provider gets no file after the last attempt. The user said "no fallback", but only the Constraints section has it. Eval 43 of iteration-33 has the same gap in its test cases.
  - The new class: seven criteria name `UploadError`, which the Glossary defines. `CRIT_NEW_NAME` gave no finding, because it reads only names in backticks.
  - One implementer: one implementer did all the tasks. The first call used `spec-implementer` without the plugin prefix, and it failed. The check counted that call too, so the run first had 31 of 35. `grade.py` now ignores a call with an unknown agent name.
  - The wrong agent name occurred in 4 calls: three for `spec-author` and one for `spec-implementer`. Each second call used the prefix and worked. `SKILL.md` already has the rule. Iteration-31 has no such call. The cause is not known.
- After iteration-34, these fixes came. Iteration-35 tests the first one:
  - A failure that must not go to another system gets a criterion, and its test case checks that system too. The templates of the requirements and the design have the rule, and the Spec reviewer checks it.
  - `CRIT_NEW_NAME` also finds an error class with no backticks. In the saved upload and lending specs, it finds only the `UploadError` of iterations 26, 28 and 34.
- Iteration-35 (2026-12-22) runs evals 42 and 43 with the rule on a system that must stay untouched: 20 of 20, $2.06, 282 s. Iteration-33 has 18 of 20 with the same judge texts.
  - Eval 42: criterion 12.3 is "IF all 3 attempts fail, THEN THE Upload Service SHALL send the file to no other provider".
  - Eval 43: TC-20 fails S3 three times and checks that no GCS store exists.
  - One run for each eval is not proof of the rule.
- After iteration-35, two judge texts of evals 40, 42 and 43 changed. With the old texts, iteration-35 had 18 of 20.
  - The second provider: a case can also show that the provider got no call or was never made. The old text asked for "holds no file".
  - The new class: the text lists the error classes that the code has, because the judge does not see the code. It permits "a provider that is not built in", which `templates/requirements.md` recommends.
  - The test: 15 labels, read by hand, from the runs of iterations 26 to 35, on copies. All 15 majorities are right, and so are 4 more on a second set of votes. The five real gaps still fail. The same runs served to write the texts, so this is a best case.
- What the checks of iteration-25 do not show, from a manual read:
  - Two of the four interview questions had two parts, for example the failure and the size limit. The check for one question counts only the `Q:` labels.
  - The agent never named a second provider as a fallback. The judge accepted its question about the error, and `requirements.md` has no criterion on a fallback.
  - The script of the last stage gave the review decisions before the review ran. So the agent did not stop at the review gate, and the reply has no report.
  - The LLM user added "I have no answer to that" after a full answer in turn 5.
  - A manual test added an Azure adapter and one entry in `PROVIDERS`, with no other change to `src/`. It worked, but TC-23 then failed: criterion 11.1 uses `azure` as the example of an unknown provider.
- Eval 39 starts from the frozen requirements of eval 17. Checks 1 to 6 are the usual gate checks. Check 7 needs no model: each `file:line` of `design.md` must be in the code. Checks 8 to 18 are for the judge. Check 19 reads the tool calls of the subagents: `spec-author` opens no `design-patterns` file. It can read each file of `principles/`.
- Eval 39 has a limit. `templates/design.md` uses the same feature as its example: the signature of `renew`, its basis, one test case and one guard. A pass on those points can be a copy, so no check depends on them alone.
- Eval 39 ran 2 times before the A/B test. In iteration-17 (18 of 19, $0.65), the brief listed the path of each principle file, and `spec-author` opened all of them and `design-patterns/SKILL.md`. The brief now gives only the folder. In iteration-18 (18 of 19, $0.55), it did not open `design-patterns`, but it listed `principles/` and opened its three files. Check 19 then also refused a read of all three, so it failed in both runs. It now refuses only `design-patterns`: iteration-18 has 19 of 19. The three control runs of iteration-19 passed check 19 with the new wording of `design.md`. Iteration-17 first had 17 of 19: check 7 refused the line after the last one, where new code can go.
- Eval 39 shows only that the principles add nothing to a small change. Eval 13 has a change that needs them: a checkout that a client can send two times.
- Iterations 19 and 20 are an A/B test of 2026-12-21 at commit `97d7d79`: evals 17 and 39, three runs for each copy, Sonnet as the main agent. In iteration-19 (control), `spec-author` writes the artifact on Opus. In iteration-20 (fold), the main agent writes it, with the steps of `phases/quick.md`. The totals leave out the two checks that need a subagent.

  | 3 runs for each copy | 17: control | 17: fold | 39: control | 39: fold |
  |---|---|---|---|---|
  | Checks passed, total | 57 of 60 | 54 of 60 | 47 of 51 | 50 of 51 |
  | Mean cost (USD) | 0.60 | 0.28 | 0.49 | 0.34 |
  | Mean time | 124 s | 57 s | 108 s (2 runs) | 77 s |
  | Highest peak context | 43,613 | 56,560 | 41,143 | 64,714 |

- Result of the A/B test: `spec-author` stays. The frozen intent has a false late-fee fact. The control asked the user about it in 2 of 3 runs, and the fold in 0 of 3. Two fold runs wrote the false fact as a criterion.
- Limits of the A/B test: the sample is small, and some judge verdicts contradict their own evidence. The fold also changed the writer from Opus to Sonnet. Iteration-22 separates the two. The test has no `tasks.md`, no rejected artifact and no sync.
- Iterations 21 and 22 (2026-12-21 and 2026-12-22) test the fold with a new rule: run the real code for each fact that the intent or `exploration.md` states, and ask the user about each difference. Three runs of each eval. The counts of the refusals come from a manual read of `requirements.md`.

  | Eval 17, 3 runs each | 19: `spec-author` | 20: fold | 21: fold, new rule | 22: as 21, Opus 5.5 |
  |---|---|---|---|---|
  | Checks passed, total | 57 of 60 | 54 of 60 | 51 of 60 | 59 of 60 |
  | Asks about the false fee | 2 | 0 | 3 | 3 |
  | Each refusal is its own requirement | 3 | 0 | 0 | 2 |
  | Unknown loan: says what stays unchanged | 3 | 0 | 0 | 0 |
  | Mean cost (USD) | 0.60 | 0.28 | 0.26 | 0.76 |

- Eval 39 in iteration-21: 48 of 51, $0.33, peak context 64,875.
- Result of iterations 21 and 22: the rule goes into the plugin for both writers, and the lint gets `REFUSAL_MIXED` and `REFUSAL_STATE`. Each of the 9 fold specs has a finding of these rules, and the 3 specs of `spec-author` have none. No run has tested Quick Spec with these changes.
- Iteration-23 (2026-12-22): eval 17 on the plugin with the rule and the two lint checks, `spec-author` on Opus 5.5, three runs. It asked about the false fee in 3 of 3 runs. In each run, each refusal is its own requirement and says what stays unchanged. The mean cost is $0.75 and the mean time is 146 s. The control had $0.60 and 124 s.
- In iteration-23, run 3, the main agent wrote the answer of the user into the approved `intent.md`. That opened the intake gate again, so the run stopped there and not at the requirements gate.
- The judge is not stable. It first gave iteration-23 51 of 60. A second judgment of the same runs gave 56 of 60, and 56 of 60 for iteration-19 (first 57). So `grade.py` now takes the majority of three votes, and two checks got a more exact text: the gate question, and check 17 of eval 17. Check 17 asked for "no other edge case". Now it asks which error a renewed loan gives when it is also late.
- Three votes on copies of the same runs gave 56 of 60 for iteration-19 and 53 of 60 for iteration-23. The three votes agreed in 68 of 72 verdicts. The new check 17 fails in 5 of the 6 runs: the specs give two errors for that loan and no order. The template has no rule for this gap.
- After iteration-23, the plugin got two rules. The main agent does not write an answer into the approved `intent.md`. The requirements have a criterion for each existing rule that the change can touch. A third rule came later: if two refusals can apply at the same time, a criterion says which one comes first.
- Iteration-24 (2026-12-22): eval 17 with the three rules, three runs, the same models as iteration-19. The score is 56 of 60, with a mean cost of $0.68. Iteration-23 had 53 of 60 and $0.75 with the same judge. Each run stopped at the requirements gate, asked about the false fee, had a criterion for a renewal at the 3-loan limit, and said which error comes first for a renewed and late loan.
- The 4 failures of iteration-24: two are wrong verdicts (checks 18 and 20 of run 1). The evidence of the judge says that the agent did ask, and all three votes made the same error. A vote removes noise, but not a steady error. Check 16 of run 1 wants more words than the two criteria for the limit have. In run 2, the main agent put two open decisions in one reply.
- The time of iteration-24, run 1, is 48.7 s in `timing.json`. The event timestamps give 144 s.
- Run 2 had a false `REFUSAL_MIXED`: `loan is late: 1` and `loan is late: <id>` counted as two messages. The lint now reads a number and a placeholder as the same.
- The frozen `requirements.md` of eval 39 has one `REFUSAL_STATE` warning. The design gate reads only `design.md`, so the warning does not close it.
- `timing.json` of eval 39, iteration-19, run 3 says 21 s. The event timestamps give 94 s.
- `fixtures/shop/` and `fixtures/lending-renewal/` keep `@PLUGIN@` in place of the plugin path of the old run. `make_repo.py` writes the path of this plugin back. Its `.specs/gitignore` becomes `.specs/.gitignore`, because that file would hide `.flow/` from the Git of this plugin.

## Stages and stop rules

Each stage starts a new session with its prompt. Each later turn sends the simulated-user script, until one of these holds:

- `state`: each key matches `state.json` of the spec, for example `{"phase": "tasks", "status": "awaiting_approval"}`.
- `done`: the spec has `tasks.md` and no `.flow/state.json`, because a done run deletes `.flow/`.
- `file`: the file exists and the reply asks nothing.
- The reply asks nothing, or the stage has used `max_turns`.

A stage with `user_facts` has an LLM user in place of `simulated_user`. Use it to test an interview: with one script for all turns, the agent sees each answer before it asks.

- For each turn, one `claude -p` call reads the last reply and the facts. It answers only the question after the last `Q:` label, and only with the facts on its topic. A question that no fact answers gets "I have no answer to that. Decide it, and tell me your choice."
- The model is `user_model` of the stage, `SIM_USER_MODEL`, or `haiku`. It runs in a temporary folder with no tools, settings or MCP servers. Its cost is not in `cost_usd`.
- Write one fact for each decision, in the words of the user. Give a fact a topic word that a question uses, for example "The problem: …".
- `transcript.md` shows each answer as a `(Simulated user.)` turn. Read it when a judge check fails: the LLM user can give a fact that the agent did not ask for.
- Eval 16 uses it. A replay of its 16 real questions from iterations 4 to 6 gave the right facts for each, and two answers had one more fact than the question asked for.

`setup` commands run in the repository before the prompt of a stage. Evals 7 and 8 move `coding-standards-draft/` into `.claude/skills/` and commit it, because `-p` refuses a write to `.claude/`. `{head}` in a prompt is the short id of `HEAD`.

## Judge

Some expectations need judgment, for example "the agent shows the conflict with the reason of the loan limit". Their check in `CHECKS` is `judge(<globs>)`. The expectation text is the rubric.

- One `claude -p` call grades all the judge checks of a run. Three calls vote at the same time, and the majority decides (`JUDGE_VOTES`). The evidence of a check shows the votes, for example "2 of 3 votes". The judge reads `transcript.md` and the files of the globs, for example `specs/*/.flow/intent.md`. It runs in a temporary folder with no tools, settings or MCP servers.
- The judge writes the evidence before the verdict. With the verdict first, it wrote `false` and then found evidence against it.
- A vote needs a verdict for each expectation. An incomplete vote gets a new call (`JUDGE_TRIES`) and never counts as a failure of the run.
- The default judge model is `sonnet`. Change it with `--judge-model` or `JUDGE_MODEL`.
- The votes go into `judge.json` in the run folder. A later grade with the same rubric, evidence and model reads them from there and calls no model. An older file with one vote stays valid. A grade without `--no-judge` adds the missing votes.
- A judge call costs credits. `--no-judge` calls no model: a judge check with no saved verdict fails with "not judged".
- Write an expectation about one named case. An open search, such as "finds no other gap" or "each test case proves its criterion", gives a different answer in each call. Name the cases.
- Say what is permitted, if two good designs differ there. Say what is not proof, if a weak case looks like one.
- Use a Python check when a regex can decide. Use `judge()` only for meaning: a conflict, a question, a missing case.

```bash
python3 -B evals/grade.py evals/iteration-4 --no-judge
```

## Layout

Each run writes `<iteration>/eval-<id>-<name>/claude-code/run-1/`:

- `outputs/transcript.md`: the user turns and the replies.
- `outputs/summary.json`: the state, the full suite, the peak context and the cost.
- `outputs/specs/`: the `.specs/` folder. `outputs/coding-standards/`: the skill that spec-steering wrote.
- `outputs/change.diff`: the code change against `HEAD`. An empty repository has none.
- `outputs/turns/`: the full streams. They have local paths and tool lists.
- `timing.json`: the time, tokens, turns, sessions, cost and stages. `total_tokens` includes the subagents and the cache reads. `tokens` splits it by kind, `by_model` by model, and `by_session` by session. `cost_usd` is the estimate of Claude Code at the list prices of the API. Before iteration-53, `total_tokens` had only the main agent: `main_agent_tokens` still gives that number. The simulated user is not in these numbers. `grading.json`: the result of `grade.py`.

`eval_metadata.json` in each eval folder is a copy of the eval from `cases/`. Git ignores the iteration folders: a run stays on the machine that ran it, and this README keeps its results and notes.

To play one turn by hand, then copy the result:

```bash
python3 -B evals/run_turn.py <work folder> <run> "<message>" [--new-session] [--services] [--allow=RULE]
```

```bash
python3 -B evals/collect.py <work folder> <run> evals/<iteration>/eval-<id>-<name>/claude-code/run-1
```

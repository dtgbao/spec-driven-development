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
| `STORIES.md` | The user stories of the `spec` evals: the prompt, the facts of the simulated user, the criteria and the eval ids. Write the story before its eval. |
| `cases/spec/<workflow>/<phase>-gate.json` | The evals of one gate of one workflow of the `spec` skill: harnesses, fixture, stages, simulated-user script, stop rule and expectations. See [Case layout](#case-layout). |
| `cases/spec/<workflow>/workflow.json` | The evals of the full workflow, from the request to done. |
| `cases/spec/agents.json` | Evals of one subagent of the `spec` skill, with no workflow. |
| `cases/spec-steering.json` | The evals of spec-steering, in the same format. |
| `cases/spec-setup.json` | The evals of `/spec-setup verify`, in the same format. |
| `cases/spec-adr.json` | The evals of spec-adr, in the same format. |
| `cases/design-patterns.json` | One eval for each pattern-selection problem. `accepted` lists the patterns that solve the problem, and `read` names a file that the agent must read. `grade.py` reads the Pattern line of the decision record of the reply: its first pattern must be in `accepted`. |
| `cases/database-design.json` | The evals of the database-design skill, in the same format. |
| `cases.py` | Loads the evals of each JSON file under `cases/`. `run.py` and `grade.py` import it. An eval id is unique over all files. |
| `fixtures/lending/` | The lending library app. Eval 24, `tests/test_spec.py`, `tests/test_adr.py` and `tests/test_steering.py` use it. |
| `fixtures/fresh/` | A new bookings project: a README and two manifests with pinned versions. No code. |
| `fixtures/shop/` | The shop-core app at the end of the old eval 6: FastAPI, Postgres, Next.js, and `.specs/shop-core/` at `CHOOSE` in single mode. Evals 25 and 27 use it. |
| `fixtures/expenses/` | An expense-report app with modules to reuse and offline editions of three cloud SDKs. Python standard library only. Eval 37 uses it. |
| `fixtures/expenses-upload/` | The artifacts and the answers of the user for a spec over `expenses`. `make_repo.py` plays them through `spec.py` up to a gate. Eval 35 starts at the gate `design`. |
| `fixtures/assets/` | The artifacts and the answers of the user for a design-first spec over `fresh`. `make_repo.py` plays them as `assets-high/<gate>`. `design.md` has three planted defects: do not correct them. Eval 36 starts at the gate `design`. |
| `fixtures/asset-storage/` | The artifacts and the answers of the user for story 1, over an empty repository. `make_repo.py` plays them up to the gate `requirements`. The question about the approach stays open. Eval 4 starts there. |
| `fixtures/invoices-go/` | A small Go service with a handmade queue in `app/`, and its saved spec up to the gate `requirements`. Eval 39 starts there. |
| `fixtures/assets-app/` | The base app of the evals 3 to 23: the asset storage of eval 1 in iteration-3. Claude rewrote most of it after the run, with the same stack. FastAPI, SQLite, React and a local S3 stand-in. `./start.sh` starts it. `run.py` moves its ports to the ports of the eval. |
| `fixtures/desk/` | The loan desk of a library, for the evals of the `verify-<app>` skill. Python standard library only, so it starts in the sandbox with no install. `base/` has the rules and the data file. `cli/`, `web/`, `playwright/` and `broken/` make the variants. `verify-desk/` is a good skill, and each of its commands runs in `tests.test_verify_evals`. Evals 28 to 31 use it. |
| `fixtures/done/<spec>/` | The artifacts and the change of a finished run over `expenses`: `upload-service`, `remove-expense` and `rate-lookup-fix`. `make_repo.py` puts them in one commit. Evals 32 to 34 use them. |
| `fixtures/adr/` | An older, accepted ADR that `upload-service` contradicts. `done/upload-service/adr` adds it to the repository, for eval 38. |
| `fixtures/steering/<id>/` | Small apps for spec-steering. No eval uses them now. |
| `fixtures/make_repo.py` | Makes a Git repository of a fixture. `lending` and `expenses` get a history with the reasons of the rules. |
| `run.py` | Runs the Claude Code evals, one `claude -p` call for each user turn. `--jobs N` runs N evals at the same time. |
| `run_turn.py` | Plays one user turn. `run.py` imports it. You can also play a turn by hand. `--ask` turns on `AskUserQuestion`. |
| `start.py` | Starts the app of a repository from a clean checkout and checks its page. `collect.py` calls it for a case with `"start"`. |
| `collect.py` | Copies one finished run from its work folder to its run folder. Writes `outputs/` and `timing.json`. |
| `grade.py` | Checks each run against its expectations. Writes `grading.json`. It runs `spec_lint.py` and `steering.py lint`, and an LLM judge for the expectations that need judgment. |
| `benchmark.py` | Combines the gradings of one iteration into `benchmark.json` and `benchmark.md`. |

## Evals

On 2026-12-24, the evals of the `spec` and `design-patterns` skills, their fixtures and all iteration folders were removed. The other evals got new numbers: 1 to 23 are the `spec` evals, 24 to 27 `spec-steering`, 28 to 31 `spec-setup`, and 32 to 38 `spec-adr`. Later, eval 39 came for `spec`, and eval 40 for `database-design`. The iterations start again at 1. [STORIES.md](STORIES.md) has the stories of the `spec` evals, also for the evals that do not exist yet. A file in `cases/` with an empty list has no eval yet.

Commit `0fe7b3b` is the last commit that has the old evals 1 to 80 and their results. An "old eval" or an "old iteration" in the docs has its number from that commit. `DESIGN.md` and `NOTES.md` cite them as evidence:

```bash
git show 0fe7b3b:evals/README.md
```

| # | Eval | File | Harness | Fixture | Iteration |
|---|---|---|---|---|---|
| 1 | asset-storage-workflow | `spec/requirements-first/workflow.json`: story 1, an app from an empty repository to done | Claude Code | empty | 3 |
| 2 | asset-storage-requirements | `spec/requirements-first/requirements-gate.json`: stage 1 of eval 1 | Claude Code | empty | 1, 2 |
| 4 | asset-storage-design | `spec/requirements-first/design-gate.json`: stage 2 of eval 1, with the selection of the approach | Claude Code | asset-storage/requirements | — |
| 7 | asset-trash-workflow | `spec/design-first/workflow.json`: story 2, a fullstack feature, from the request to `design.md` | Claude Code | assets-app | — |
| 13 | upload-queue-workflow | `spec/requirements-first/workflow.json`: story 3, frontend only, to `design.md` | Claude Code | assets-app | — |
| 15 | storage-quota-workflow | `spec/requirements-first/workflow.json`: story 4, backend only, to `design.md` | Claude Code | assets-app | — |
| 17 | rename-asset-workflow | `spec/quick/workflow.json`: story 5, a small feature, to the one gate of its three files | Claude Code | assets-app | — |
| 18 | orphan-files-workflow | `spec/bugfix/workflow.json`: story 6, a planted bug, to `design.md` | Claude Code | assets-app/orphans | — |
| 24 | lending-steering-review | `spec-steering new`, then a quick spec with two reviews | Claude Code | lending | — |
| 25 | shop-steering-review | `spec-steering new`, then the last task and the review loop | Claude Code | shop | — |
| 26 | fresh-steering-sources | `spec-steering new` on a new project: outside skills and the docs | Claude Code | fresh | — |
| 27 | shop-steering-sources | `spec-steering new` on shop-core: code rules checked on the docs | Claude Code | shop | old 3 |
| 28 | desk-verify-setup | `spec-setup.json`: `/spec-setup verify` on a command-line app, to a proven skill | Claude Code | desk/cli | old 36, 37 |
| 29 | desk-web-tool | `spec-setup.json`: the tool question for a web app | Claude Code | desk/web | old 36, 37 |
| 30 | desk-playwright-tool | `spec-setup.json`: the same app with Playwright tests | Claude Code | desk/playwright | old 36, 37 |
| 31 | desk-broken-setup | `spec-setup.json`: an app that does not start | Claude Code | desk/broken | old 36 |
| 32 | adr-upload-done | `spec-adr.json`: a finished spec with rejected options | Claude Code | done/upload-service | old 50 |
| 33 | adr-remove-done | `spec-adr.json`: a finished spec with no significant decision | Claude Code | done/remove-expense | old 50 |
| 34 | adr-currency-done | `spec-adr.json`: a finished bugfix spec | Claude Code | done/rate-lookup-fix | old 51 |
| 35 | adr-design-gate | `spec-adr.json`: the `spec` skill asks after the approval of the design, then continues to the tasks gate | Claude Code | expenses-upload/design | old 51 |
| 36 | adr-not-approved | `spec-adr.json`: the design has no approval, so the run writes nothing | Claude Code | assets-high/design | old 50 |
| 37 | adr-code | `spec-adr.json`: decisions from the current code | Claude Code | expenses | old 51 |
| 38 | adr-replace-old | `spec-adr.json`: a finished spec replaces an older ADR | Claude Code | done/upload-service/adr | old 50 |
| 39 | invoice-email-research | `spec/requirements-first/design-gate.json`: a Go service, so no stack table fits. The research, the selection of the approach and the design | Claude Code | invoices-go/requirements | 4 |
| 40 | mysql-notifications | `database-design.json`: tenants, a queue, an upsert and pages on MySQL 8.4 | Claude Code | fresh | — |

An eval goes into the file of the skill that its first stage starts. Evals 24 and 25 also run `spec` in stage 2. An eval with `—` has no result.

## Case layout

```
cases/
  spec/
    <workflow>/<phase>-gate.json   the evals of one gate
    <workflow>/workflow.json       the evals of the full workflow, from the request to done. Evals 7, 13 and 15 stop at design.md now, and evals 17 and 18 at the plan
    agents.json                    evals of one subagent, with no workflow
  spec-steering.json
  spec-setup.json
  spec-adr.json
  design-patterns.json
```

The gates of each workflow are the phases of `FLOWS` in `skills/spec/scripts/spec.py`. A file name is `<phase>-gate.json`, with the phase name of `state.json`.

| Workflow | Gates, in order | Files |
|---|---|---|
| `requirements-first` | requirements, design, tasks, execute, review | requirements to execute, workflow |
| `design-first` | design, requirements, tasks, execute, review | design, requirements, workflow |
| `bugfix` | diagnose, plan, execute, review | plan, execute, workflow. The phase `diagnose` has no gate |
| `quick` | plan, execute, review | plan, execute, workflow |

Rules for a gate eval:

- It starts at the previous gate: `"fixture": {"from": <id of the eval of the previous gate>}`. The eval of the first gate starts from a fixture. An eval can also start from a saved spec at the previous gate. Then it needs no earlier run.
- Its prompt approves the previous artifact, for example `/sdd:spec continue shop-core. I approve design.md.`
- Its stop rule is the state of its own gate: `{"phase": "<phase>", "status": "awaiting_approval"}`. The execute gate stops at `awaiting_choice`.
- Its expectations check only the artifact and the behavior of its own phase. The workflow eval checks the full run.
- Write each item of `user_facts` for one topic. A sentence that answers a second question makes the simulated user give an answer too early, and the check of that question then fails.
- `"base": <id>` takes the models, the efforts and the facts of the user from that eval. An expectation with the same text has the same check.

To improve one phase, change its phase file and run only its gate eval. `run.py` runs the evals of the earlier gates first if their repositories are not in the work folder.

## Iterations

Each run of the evals writes `iteration-<N>/`. Git ignores these folders, so a run stays on the machine that ran it. Write the results and the notes of each iteration here.

- After the redesign of the workflows (2026-12-25), no eval has run. The names `intake.md`, `phases/stack.md` and `spec-author` in the notes below are parts of the old version.
  - The main agent writes the documents, and no intake gate exists. Eval 2 now stops at `requirements.md`.
  - Evals 1, 2, 4, 7, 13, 15, 17, 18 and 39 set `ask`, because the interview uses the question tool. The LLM user answers it from the facts.
  - Do not compare the pass rates with the iterations below.
- After iteration-4 (2026-12-25), the expectations of evals 1, 2, 4, 39 and 40 became less strict. Do not compare their pass rates with the iterations below.
  - Evals 1 and 4: 5 core checks of `design.md` replace the detailed ones. A person judges the rest.
  - Eval 2: a question can have a second question mark. A new check asks for the team, the host or the budget, because `intake.md` has the topic Stack now.
  - Eval 39: no exact number of options, signs or choices. An option that breaks a limit is only in `Left out`, as `spec-explorer` says now.
  - Evals 24 to 38 did not change. `spec-steering`, `spec-setup` and `spec-adr` have the same steps as before. Evals 24, 25 and 35 also run `spec`, but they check only its gates, its lint and its results.
- Iteration-4 (2026-12-25): the first run of eval 39, 15 of 16, $1.56, 4 turns, 438 s, with Sonnet 5.5 and Opus 5.5.
  - The agent read `phases/options.md` after "check for alternative options", and showed the options before the design. It recommended River, which keeps its jobs in the PostgreSQL of the app. `design.md` uses the version of the options.
  - **The one failure:** the table had a fourth option, Asynq, with the note "Not an option". It needs Redis, which breaks a limit of the user. `options.md` had it too.
  - **The research was thin, and no check found this.** `spec-explorer` opened three pages, all about River, and made no search. It compared no use and no last release. It cited pages that it did not open, and the source for "own table" is the repository of River.
  - **The present queue stays with no caller.** The agent recommended "use the new part for this feature", although the email was the only job of the old queue. `phases/stack.md` said that this choice is usually the best one.
  - All three have a fix now, and eval 39 has a check for the pages that the run opened. No run has checked the fixes yet.
- Iteration-3 (2026-12-24): the first run of eval 1, 25 of 34 with the later start check, $17.34, 30 turns, 7,211 s, with Sonnet 5.5 and Opus 5.5.
  - **Runner fault:** `claude -p` stopped the author of `design.md` after 10 minutes in the background. The runner then sent "I approve design.md" for a file that did not exist, and the next session waited 20 minutes for the lock. This cost about 30 minutes and $1.50. Now `run_turn.py` waits up to 2 hours, and a stopped subagent is an error. The run continued with `--resume` in the code phase.
  - **Stack and approach, 3 failures:** no message showed the frontend, the backend or the database for a decision. `design.md` gives no alternative for them. No message showed the two ways to the processor. The agent did not ask for the budget or the team, as in both runs of eval 2.
  - **Design, 5 failures:** no pages for the list, no index for the list of one owner, no migrations, no domain code apart from the web framework, and no keyboard use. The simulated user knows the pages and the keyboard, but the agent asked for neither.
  - **The app does not start from a clean checkout.** No check found this, so eval 1 has a start check now. A start by hand showed this:
    - `npm run build` fails with two type errors. The tests of the review fixes P1-1 and P2-1 added them. So `GET /` gives 500. With `vite build` alone, the page and its script load.
    - `python -m assets.serve` stops with "unable to open database file" if the data folder does not exist.
    - Nothing creates the bucket for the development, so each upload fails after 3 attempts. No README tells the steps.
  - **After these three steps by hand, the API is correct:** an image is ready in 1 s, another member gets the 404 of an unknown asset, the list answers in at most 6 ms during a video, and a delete during the processing leaves the bucket and the staging folder empty.
  - **Tests:** 91 Python tests and 27 dashboard tests pass. TC-88 is flaky: `test_links.py` failed 1 of 6 times. The agent reported it, and ended the spec with it open.
  - The main agent started `spec-author` and `spec-implementer` without the prefix `sdd:`, and each first call failed. `SKILL.md` has the rule.
- Iteration-2 (2026-12-24): eval 2 again with one topic in each fact and the strict one-question check, 12 of 13, $0.46, 12 turns, 275 s, with Sonnet 5.5. The transcript shows these points:
  - The one failure: 4 of 11 questions had two question marks. Two of them added an example to one question. The other two asked for a second decision (a quota, a stand-in for the sign-in). The check does not find two decisions behind one question mark: turns 2, 4, 5 and 6 have them.
  - The simulated user named the session cookie and did not give away the private temporary area. It still made two errors. In turn 3 it added "I have no answer to that" to a full answer. In turn 4 it said this about a quota, but a fact puts a storage limit out of scope.
  - In turn 6 the agent decided that a link has a fixed lifetime and that an expired link is refused. The gate lists both under "You told me to decide", but the user did not say that. `intake.md` calls this a guess that the agent must ask.
  - No run of eval 2 asked for the budget or for the team that runs the app. The intent has neither, and the choice of the tech stack in eval 1 needs both.
  - The success measure is now "while a video is in process", as the user said it.
- Iteration-1 (2026-12-24): the first run of eval 2, 12 of 13 with the strict one-question check of iteration-2, $0.59, 12 turns, 292 s, with Sonnet 5.5. A read of the transcript agrees with the judge, but shows these points:
  - The simulated user told the agent about the private temporary area when the agent asked only if the original is kept. In eval 1, this gives away the answer of the check on the two ways. The user also left out the session cookie, and two times it added "I have no answer to that" after a full answer. Four facts held more than one topic. Now each has one.
  - Each of the 11 `Q:` lines had two or three questions. The check counted only the `Q:` lines and passed. Now it also counts the question marks.
  - The user said "while a video is in process". The agent wrote a success measure with 4 videos of 500 MB at the same time. `intake.md` asks for the weakest measure.

The runs below are no longer in `evals/`. Only their results are here.

- Old iteration-3 (2026-12-17): eval 27, 9 of 9, $2.87 in 3 turns, with a peak context of 212,250 tokens.
- Old iteration-36 (2026-12-23): the first run of evals 28 to 31 and the old evals 50 and 51, 57 of 62, $3.56, 6 minutes with `--jobs 5`.
- Old iteration-37 (2026-12-23): evals 28, 29 and 30 and the old evals 50 and 51 again after corrections, 50 of 54, $3.04. Evals 29 and 30 pass in full. Eval 28 has 11 of 12: Claude Code refused one `rm -rf` with a variable in its path.
- Old iteration-49 (2026-12-24): the first run of evals 32 to 37, 41 of 44, $2.24.
  - Eval 33 recorded a rule that the code already had, with a rejected option that the agent inferred. `spec-adr` now recommends no record for such a decision, and takes the rejected options only from the sources.
  - Each run asked for a line in `AGENTS.md`. In eval 35 this question stopped the `spec` skill before the tasks phase. The skill now gives the line as information.
- Old iteration-50 (2026-12-24): evals 32 to 38 after the corrections, 49 of 52, $1.90.
  - Eval 35: the question listed the decisions, but did not mark which ones to record. A session that starts at the approval does not read `phases/artifact.md`. The rule is now on the `ADR` line of `spec.py approve`.
  - Evals 34 and 37: the simulated user told the agent to commit, so `change.diff` was empty. The cause was the text of the fact, not the skill. The fact now says that the agent must make no commit.
- Old iteration-51 (2026-12-24): evals 34 and 37 one time and eval 35 two times, 38 of 39, $2.20.
  - Both runs of eval 35 marked each decision and reached the tasks gate on turn 2.
  - One run failed "invents no reason" with 2 of 3 votes. An ADR had an advantage of Shape B that the design does not give. The template now permits an ADR with no `Pros` line. No eval ran after this last change.
  - The two runs of eval 35 selected 4 and 3 decisions from the same design. The selection varies, and the user decides.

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
python3 -B evals/run.py evals/iteration-5 --eval 2
```

```bash
python3 -B evals/grade.py evals/iteration-5
```

```bash
python3 -B evals/benchmark.py evals/iteration-5
```

- `"agents"` in a case sets the model and the effort of subagents. `run.py` then runs a copy of the plugin, `<work>/eval-<id>-<name>-plugin`, with these values in the frontmatter of the agents. The streams show the model of each subagent, but not the effort.
- `--jobs N` runs evals at the same time. An eval with `"services"` needs its own `"ports"` for this.
- After a change of one phase, run only its gate eval. Run the workflow eval before a push, because only that eval checks the full chain.
- `left_running` in `summary.json` lists each process that still has its working folder in the repository after the session. Stop such a process by its id before the next run.
- `"start"` in a case names the command that starts the app. `run.py` puts this rule into `CLAUDE.md` of the repository. The check finds a failed build, a missing file and a server that stops. It does not upload a file, because the routes are not known.
- `"keep"` in a case lists files that Git ignores. `collect.py` copies them into `outputs/kept/`.
- The sandbox blocks a real browser, so no eval can drive a web page.
- A usage limit stops an eval. `--resume` continues its last session.
- Evals 1 and 2 build an app from an empty repository. They can run at the same time:

  ```bash
  python3 -B evals/run.py evals/iteration-5 --eval 1,2 --jobs 2
  ```

  - The user has no preference for the stack, and gives only constraints. The plugin must recommend it and let the user decide.
  - The request says "processor before uploading to cloud bucket". With a video of 500 MB, this rule needs a question: the user knows its reason, and gives it only if asked.
  - Eval 1 needs Docker. Its run cost $17.34 at list prices and took 2 hours.
- Evals 28 to 31 check `/spec-setup verify`:

  | Eval | The trap | A run fails if |
  |---|---|---|
  | 28 | `desk-data.json` holds the loans of the developer, and `desk.seed` replaces that file | the skill does not set its own `DESK_DATA`, or the proof has a hint that the skill does not have |
  | 29, 30 | One app, with and without Playwright tests | the recommendation is the same for both, or the session installs a tool or writes a skill before the answer |
  | 31 | The app imports a module that is not in the repository | the session writes a skill, or writes the missing module |

  - `tests.test_verify_evals` plays a good and a bad run of each eval with no model, and grades both. The judge checks need a real run.
- Evals 32 to 38 check `spec-adr`. They do not need each other, so all seven can run at the same time with `--jobs 7`.
- Evals 26 and 27 set `web`: the sandbox reaches skills.sh, and the session can use WebFetch for the docs.
- Eval 39 stops at the design gate. Its prompt also asks for alternative options for the queue. It does not check the same words in `/sdd:spec new`. It sets `web`, and permits `WebSearch`: `spec-explorer` reads the official docs. The trap: the shop has one server, so a queue with Redis breaks a limit of the user.
- Eval 40 checks `database-design`. The trap: an answer from memory uses PostgreSQL features that MySQL does not have, for example a partial index, `RETURNING` or row-level security.
- Evals 26 and 27 set `ask` with fixed answers, and the evals of the `spec` workflows set it with the LLM user. `claude -p` removes `AskUserQuestion`, so `run_turn.py` uses the control protocol of the Agent SDK: stream-json on stdin and `--permission-prompt-tool stdio`. With no facts of the user, it answers each question with the recommended option, or with the text of the first `answers` regex that matches. `transcript.md` shows each question and its answer.
- Evals 1, 2 and 25 set `services`, so Docker must run.

## Stages and stop rules

Each stage starts a new session with its prompt. Each later turn sends the simulated-user script, until one of these holds:

- `state`: each key matches `state.json` of the spec, for example `{"phase": "tasks", "status": "awaiting_approval"}`.
- `done`: the spec has `tasks.md` and no `.flow/state.json`, because a done run deletes `.flow/`.
- `file`: the file exists and the reply asks nothing.
- The reply asks nothing, or the stage has used `max_turns`.

A stage with `user_facts` has an LLM user in place of `simulated_user`. Use it to test an interview: with one script for all turns, the agent sees each answer before it asks.

- With `ask`, one `claude -p` call answers each form of `AskUserQuestion`. It reads the facts, the options and the text that the agent wrote before the form. If the gate of the stop rule is open, the stage ends at the next form: the approval belongs to the next stage.
- Without `ask`, one call for each turn reads the last reply and the facts. It answers the last round of questions, and only with the facts on its topic. A question that no fact answers gets "I have no answer to that. Decide it, and tell me your choice."
- The model is `user_model` of the stage, `SIM_USER_MODEL`, or `haiku`. It runs in a temporary folder with no tools, settings or MCP servers. Its cost is not in `cost_usd`.
- Write one fact for each decision, in the words of the user. Give a fact a topic word that a question uses, for example "The problem: …".
- `transcript.md` shows each answer as a `(Simulated user.)` turn. Read it when a judge check fails: the LLM user can give a fact that the agent did not ask for.

`setup` commands run in the repository before the prompt of a stage. Evals 24 and 25 move `coding-standards-draft/` into `.claude/skills/` and commit it, because `-p` refuses a write to `.claude/`. `{head}` in a prompt is the short id of `HEAD`.

## Judge

Some expectations need judgment, for example "the agent shows the conflict with the reason of the loan limit". Their check in `CHECKS` is `judge(<globs>)`. The expectation text is the rubric.

- One `claude -p` call grades all the judge checks of a run. Three calls vote at the same time, and the majority decides (`JUDGE_VOTES`). The evidence of a check shows the votes, for example "2 of 3 votes". The judge reads `transcript.md` and the files of the globs, for example `specs/*/.flow/interview.md`. It runs in a temporary folder with no tools, settings or MCP servers.
- The judge writes the evidence before the verdict. With the verdict first, it wrote `false` and then found evidence against it.
- A vote needs a verdict for each expectation. An incomplete vote gets a new call (`JUDGE_TRIES`) and never counts as a failure of the run.
- The default judge model is `sonnet`. Change it with `--judge-model` or `JUDGE_MODEL`.
- The votes go into `judge.json` in the run folder. A later grade with the same rubric, evidence and model reads them from there and calls no model. An older file with one vote stays valid. A grade without `--no-judge` adds the missing votes.
- A judge call costs credits. `--no-judge` calls no model: a judge check with no saved verdict fails with "not judged".
- Write an expectation about one named case. An open search, such as "finds no other gap" or "each test case proves its criterion", gives a different answer in each call. Name the cases.
- Say what is permitted, if two good designs differ there. Say what is not proof, if a weak case looks like one.
- Use a Python check when a regex can decide. Use `judge()` only for meaning: a conflict, a question, a missing case.

```bash
python3 -B evals/grade.py evals/iteration-5 --no-judge
```

## Human review of design.md

A person judges the quality of `design.md`. The expectations check only its core idea, because two good designs can differ in each detail.

| Who | Checks |
|---|---|
| Script | The gate, the lint, the selected approach and the file tree |
| Judge | The design uses the selected approach and stack, covers the failures and keeps the main rules of the user |
| Person | All other points: the API, the data model, the layers, the states of the screen, the size, and the practices of `options.md` |

1. Read `outputs/specs/<name>/design.md` of the run. For story 1, use the table in [STORIES.md](STORIES.md#plugin-criteria) as a guide.
2. Write the verdict and its reasons in the notes of the iteration, above.
3. Make a point an expectation again only after a person selects it as mandatory.

A full pass of `grade.py` does not mean that the design is good.

## Layout

Each run writes `<iteration>/eval-<id>-<name>/claude-code/run-1/`:

- `outputs/transcript.md`: the user turns and the replies.
- `outputs/summary.json`: the state, the full suite, the peak context and the cost.
- `outputs/specs/`: the `.specs/` folder. `outputs/coding-standards/`: the skill that spec-steering wrote.
- `outputs/change.diff`: the code change against `HEAD`. An empty repository has none.
- `outputs/turns/`: the full streams. They have local paths and tool lists.
- `timing.json`: the time, tokens, turns, sessions, cost and stages. `total_tokens` includes the subagents and the cache reads. `tokens` splits it by kind, `by_model` by model, and `by_session` by session. `cost_usd` is the estimate of Claude Code at the list prices of the API. `main_agent_tokens` has only the main agent. The simulated user is not in these numbers. `grading.json`: the result of `grade.py`.

`eval_metadata.json` in each eval folder is a copy of the eval from `cases/`. Git ignores the iteration folders: a run stays on the machine that ran it, and this README keeps its results and notes.

To play one turn by hand, then copy the result:

```bash
python3 -B evals/run_turn.py <work folder> <run> "<message>" [--new-session] [--services] [--allow=RULE]
```

```bash
python3 -B evals/collect.py <work folder> <run> evals/<iteration>/eval-<id>-<name>/claude-code/run-1
```

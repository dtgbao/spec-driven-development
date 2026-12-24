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
| `fixtures/lending/` | The lending library app. No eval uses it now. `tests/test_spec.py`, `tests/test_adr.py` and `tests/test_steering.py` use it. |
| `fixtures/make_repo.py` | Makes a Git repository of a fixture. `lending` gets a history with the reasons of the rules. |
| `run.py` | Runs the Claude Code evals, one `claude -p` call for each user turn. `--jobs N` runs N evals at the same time. |
| `run_turn.py` | Plays one user turn. `run.py` imports it. You can also play a turn by hand. `--ask` turns on `AskUserQuestion`. |
| `collect.py` | Copies one finished run from its work folder to its run folder. Writes `outputs/` and `timing.json`. |
| `grade.py` | Checks each run against its expectations. Writes `grading.json`. It runs `spec_lint.py` and `steering.py lint`, and an LLM judge for the expectations that need judgment. |
| `benchmark.py` | Combines the gradings of one iteration into `benchmark.json` and `benchmark.md`. |

## Evals

No eval exists now. On 2026-12-24, all evals, their fixtures and their results were removed, to make a new set. The files of `cases/` stay, each with an empty list.

Commit `0fe7b3b` is the last commit that has the old evals 1 to 80 and their results. `DESIGN.md` and `NOTES.md` cite them as evidence:

```bash
git show 0fe7b3b:evals/README.md
```

| # | Eval | File | Harness | Fixture | Iteration |
|---|---|---|---|---|---|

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

| Workflow | Gates, in order | Files |
|---|---|---|
| `requirements-first` | intake, requirements, design, tasks, execute, review | intake to execute, workflow |
| `design-first` | intake, design, requirements, tasks, execute, review | design, requirements, workflow |
| `bugfix` | intake, diagnose, bugfix, design, tasks, execute, review | intake to execute, workflow. The phase `diagnose` has no gate |
| `quick` | intake, quick, execute, review | intake, quick, execute, workflow |

Rules for a gate eval:

- It starts at the previous gate: `"fixture": {"from": <id of the eval of the previous gate>}`. The eval of the intake gate starts from a fixture. An eval can also start from a saved spec at the previous gate. Then it needs no earlier run.
- Its prompt approves the previous artifact, for example `/sdd:spec continue shop-core. I approve design.md.`
- Its stop rule is the state of its own gate: `{"phase": "<phase>", "status": "awaiting_approval"}`. The execute gate stops at `awaiting_choice`.
- Its expectations check only the artifact and the behavior of its own phase. The workflow eval checks the full run.
- Write each item of `user_facts` for one topic. A sentence that answers a second question makes the simulated user give an answer too early, and the check of that question then fails.
- `"base": <id>` takes the models, the efforts and the facts of the user from that eval. An expectation with the same text has the same check.

To improve one phase, change its phase file and run only its gate eval. `run.py` runs the evals of the earlier gates first if their repositories are not in the work folder.

## Iterations

Each run of the evals writes `iteration-<N>/`. Git ignores these folders, so a run stays on the machine that ran it. Write the results and the notes of each iteration here.

No iteration exists now.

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

- `"agents"` in a case sets the model and the effort of subagents. `run.py` then runs a copy of the plugin, `<work>/eval-<id>-<name>-plugin`, with these values in the frontmatter of the agents. The streams show the model of each subagent, but not the effort.
- `--jobs N` runs evals at the same time. An eval with `"services"` needs its own `"ports"` for this.
- After a change of one phase, run only its gate eval. Run the workflow eval before a push, because only that eval checks the full chain.
- `left_running` in `summary.json` lists each process that still has its working folder in the repository after the session. Stop such a process by its id before the next run.
- `"keep"` in a case lists files that Git ignores. `collect.py` copies them into `outputs/kept/`.
- The sandbox blocks a real browser, so no eval can drive a web page.
- A usage limit stops an eval. `--resume` continues its last session.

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

`setup` commands run in the repository before the prompt of a stage. Use one to move a file into `.claude/`, because `-p` refuses a write there. `{head}` in a prompt is the short id of `HEAD`.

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
- `timing.json`: the time, tokens, turns, sessions, cost and stages. `total_tokens` includes the subagents and the cache reads. `tokens` splits it by kind, `by_model` by model, and `by_session` by session. `cost_usd` is the estimate of Claude Code at the list prices of the API. `main_agent_tokens` has only the main agent. The simulated user is not in these numbers. `grading.json`: the result of `grade.py`.

`eval_metadata.json` in each eval folder is a copy of the eval from `cases/`. Git ignores the iteration folders: a run stays on the machine that ran it, and this README keeps its results and notes.

To play one turn by hand, then copy the result:

```bash
python3 -B evals/run_turn.py <work folder> <run> "<message>" [--new-session] [--services] [--allow=RULE]
```

```bash
python3 -B evals/collect.py <work folder> <run> evals/<iteration>/eval-<id>-<name>/claude-code/run-1
```

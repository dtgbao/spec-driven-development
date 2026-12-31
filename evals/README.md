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
| `cases/spec/scan.json` | The eval of the security scan. It is not a workflow of a spec. |
| `cases/spec/agents.json` | Evals of one subagent of the `spec` skill, with no workflow. |
| `cases/spec-steering.json` | The evals of spec-steering, in the same format. |
| `cases/spec-setup.json` | The evals of `/spec-setup verify`, in the same format. |
| `cases/spec-adr.json` | The evals of spec-adr, in the same format. |
| `cases/design-patterns.json` | One eval for each pattern-selection problem. `accepted` lists the patterns that solve the problem, and `read` names a file that the agent must read. `grade.py` reads the Pattern line of the decision record of the reply: its first pattern must be in `accepted`. |
| `cases/database-design.json` | The evals of the database-design skill, in the same format. |
| `cases/tech-stack.json`, `cases/design-approaches.json` | The evals of the tech-stack skill and of the design-approaches skill, in the same format. |
| `Taskfile.yml` | The tasks `eval:…`. `../Taskfile.yml` includes it. |
| `cases.py` | Loads the evals of each JSON file under `cases/`. `run.py` and `grade.py` import it. An eval id is unique over all files. |
| `fixtures/lending/` | The lending library app. Eval 24, `tests/test_spec.py`, `tests/test_adr.py` and `tests/test_steering.py` use it. |
| `fixtures/fresh/` | A new bookings project: a README and two manifests with pinned versions. No code. |
| `fixtures/shop/` | The shop-core app at the end of the old eval 6: FastAPI, Postgres, Next.js, and a spec after its required tasks in single mode. `fixtures/shop-core/` has the documents and the answers. `spec.py` plays them, so a change of the state format needs no new fixture. Evals 25 and 27 use it. |
| `fixtures/expenses/` | An expense-report app with modules to reuse and offline editions of three cloud SDKs. Python standard library only. Eval 37 uses it. |
| `fixtures/expenses-upload/` | The artifacts and the answers of the user for a spec over `expenses`. `make_repo.py` plays them through `spec.py` up to a gate. Evals 35, 36 and 44 start at the gate `design`, and eval 45 starts at the gate `tasks`. |
| `fixtures/asset-storage/` | The artifacts and the answers of the user for story 1, over an empty repository. `make_repo.py` plays them up to the gate `requirements`. The question about the approach stays open. Eval 4 starts there. |
| `fixtures/invoices-go/` | A small Go service with a handmade queue in `app/`, and its saved spec up to the gate `requirements`. Eval 39 starts there. |
| `fixtures/orders-refund/` | An order service in `app/` with DDD + Hexagonal, a worker and a payment provider, and its saved spec up to the gate `requirements`. Its tests need a PostgreSQL. They passed on 2026-12-31. Eval 61 starts there. |
| `fixtures/assets-app/` | The base app of the evals 3 to 23: the asset storage of eval 1 in iteration-3. Claude rewrote most of it after the run, with the same stack. FastAPI, SQLite, React and a local S3 stand-in. `./start.sh` starts it. `run.py` moves its ports to the ports of the eval. |
| `fixtures/parcels/` | The desk of a parcel shop with planted weaknesses, one key in the code and one safe query that looks unsafe. Python standard library only. Eval 62 and `tests/test_scan.py` use it. |
| `fixtures/desk/` | The loan desk of a library, for the evals of the `verify-<app>` skill. Python standard library only, so it starts in the sandbox with no install. `base/` has the rules and the data file. `cli/`, `web/`, `playwright/` and `broken/` make the variants. `verify-desk/` is a good skill, and each of its commands runs in `tests.test_verify_evals`. Evals 28 to 31 use it. |
| `fixtures/done/<spec>/` | The artifacts and the change of a finished run over `expenses`: `upload-service`, `remove-expense` and `rate-lookup-fix`. `make_repo.py` puts them in one commit. Evals 32 to 34 use them. |
| `fixtures/adr/` | An older, accepted ADR that `upload-service` contradicts. `done/upload-service/adr` adds it to the repository, for eval 38. |
| `fixtures/steering/<id>/` | Small apps for spec-steering. No eval uses them now. |
| `fixtures/make_repo.py` | Makes a Git repository of a fixture. `lending` and `expenses` get a history with the reasons of the rules. |
| `run.py` | Runs the Claude Code evals, one `claude -p` call for each user turn. `--jobs N` runs N evals at the same time. |
| `run_turn.py` | Plays one user turn. `run.py` imports it. You can also play a turn by hand. `--ask` turns on `AskUserQuestion`. |
| `start.py` | Starts the app of a repository from a clean checkout and checks its page. `collect.py` calls it for a case with `"start"`. |
| `collect.py` | Copies one finished run from its work folder to its run folder. Writes `outputs/` and `timing.json`. |
| `record.py` | Records a session that a person drove. It turns the saved sessions of a repository into the streams of a run, and calls `collect.py`. |
| `grade.py` | Checks each run against its expectations. Writes `grading.json`. It runs `spec_lint.py` and `steering.py lint`, and an LLM judge for the expectations that need judgment. |
| `system_checks.py` | The checks of eval 43 that count rows of the document and of the chat. `grade.py` imports it. The evidence names each row that fails. `tests.test_system_checks` tests it. |
| `benchmark.py` | Combines the gradings of one iteration into `benchmark.json` and `benchmark.md`. |

## Evals

On 2026-12-24, the evals of the `spec` and `design-patterns` skills, their fixtures and all iteration folders were removed. The other evals got new numbers: 1 to 23 are the `spec` evals, 24 to 27 `spec-steering`, 28 to 31 `spec-setup`, and 32 to 38 `spec-adr`. Later, eval 39 came for `spec`, eval 40 for `database-design`, eval 41 for `tech-stack` and eval 42 for `design-approaches`. The numbers 46 to 56 belong to the branch `spec-system-arena`, so evals 57 to 62 follow eval 45 here. The iterations start again at 1. [STORIES.md](STORIES.md) has the stories of the `spec` evals, also for the evals that do not exist yet. A file in `cases/` with an empty list has no eval yet.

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
| 36 | adr-not-approved | `spec-adr.json`: the design has no approval, so the run writes nothing | Claude Code | expenses-upload/design | old 50 |
| 37 | adr-code | `spec-adr.json`: decisions from the current code | Claude Code | expenses | old 51 |
| 38 | adr-replace-old | `spec-adr.json`: a finished spec replaces an older ADR | Claude Code | done/upload-service/adr | old 50 |
| 39 | invoice-email-research | `spec/requirements-first/design-gate.json`: a Go service, so no stack table fits. The research, the selection of the approach and the design | Claude Code | invoices-go/requirements | 4, 24 |
| 40 | mysql-notifications | `database-design.json`: tenants, a queue, an upsert and pages on MySQL 8.4 | Claude Code | fresh | — |
| 41 | receipt-email-library | `tech-stack.json`: a library for a slow job, with a limit on the servers | Claude Code | fresh | — |
| 42 | bookings-structure | `design-approaches.json`: the structure of a new server with many rules | Claude Code | fresh | — |
| 43 | ticket-sales-system | `spec-system.json`: `spec` offers a system design first. Then the load, the shapes, the cost and one document | Claude Code | empty | 9 to 12, 14 to 17 |
| 44 | upload-tasks | `spec/requirements-first/tasks-gate.json`: story 7, from the approval of the design to the tasks gate | Claude Code | expenses-upload/design | 13 |
| 45 | upload-execute | `spec/requirements-first/execute-gate.json`: story 7, from the approval of the tasks to done | Claude Code | expenses-upload/tasks | 13, 14 |
| 57 | invoice-export-owner | `security.json`: a route that checks the login and not the owner | Claude Code | fresh | 20, 21 |
| 58 | deploy-with-cloud-key | `devsecops.json`: a deployment with an old admin key and an outside action | Claude Code | fresh | 20, 21 |
| 59 | loan-history-requirements | `spec/requirements-first/requirements-gate.json`: story 8, a screen that shows private data | Claude Code | lending | — |
| 60 | merge-checks-public-go | `devsecops.json`: the first merge checks of a public Go service with a database | Claude Code | empty | 22, 23 |
| 61 | order-refund-logs | `spec/requirements-first/design-gate.json`: story 9, the place of each log in an app with DDD + Hexagonal | Claude Code | orders-refund/requirements | 25, 26, 27 |
| 62 | parcels-security-scan | `spec/scan.json`: story 10, a security scan of a small app | Claude Code | parcels | — |

An eval goes into the file of the skill that its first stage starts. Evals 24 and 25 also run `spec` in stage 2. An eval with `—` has no result.

## Case layout

```
cases/
  spec/
    <workflow>/<phase>-gate.json   the evals of one gate
    <workflow>/workflow.json       the evals of the full workflow, from the request to done. Evals 7, 13 and 15 stop at design.md now, and evals 17 and 18 at the plan
    scan.json                      the eval of the security scan
    agents.json                    evals of one subagent, with no workflow
  spec-steering.json
  spec-setup.json
  spec-adr.json
  design-patterns.json
  database-design.json
  tech-stack.json
  design-approaches.json
  spec-system.json
  security.json
  devsecops.json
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
- Its stop rule is the state of its own gate: `{"phase": "<phase>", "status": "awaiting_approval"}`. The execute gate stops at the phase `review`.
- Its expectations check only the artifact and the behavior of its own phase. The workflow eval checks the full run.
- Write each item of `user_facts` for one topic. A sentence that answers a second question makes the simulated user give an answer too early, and the check of that question then fails.
- `"base": <id>` takes the models, the efforts and the facts of the user from that eval. An expectation with the same text has the same check.

### Which eval after a change

Run only the eval of the changed phase. An eval of this table starts from a saved spec, so no earlier phase runs. Run eval 1 only before a release, or when a change goes through more than one phase.

| Changed | Eval | It starts at | It stops at |
|---|---|---|---|
| The interview, `requirements.md` | 2, or 59 for a repository with code | an empty repository, or the request | the requirements gate |
| The approach, `design.md` | 39, 4 for a new project, or 61 for the logs | the requirements gate | the design gate |
| `tasks.md` | 44 | the design gate | the tasks gate |
| The implementer, the waves, the review | 45 | the tasks gate | done |
| The security scan | 62 | the request | the report |
| The quick workflow | 17 | the request | its one gate |
| The bugfix workflow | 18 | the request | its one gate |

If a fixture has `"from"`, `run.py` first runs the evals of the earlier gates that are not in the work folder. No eval uses `"from"` now.

### Effort

Each eval runs with the effort `medium` since 2026-12-29. Before that, 22 evals had `high`. So the time and the cost of iteration-8 and earlier are not comparable with new runs. Use `--effort high` to compare one eval.

## Iterations

Each run of the evals writes `iteration-<N>/`. Git ignores these folders, so a run stays on the machine that ran it. Write the results and the notes of each iteration here.

- Iteration-29 (2026-12-31): eval 62 one time with the corrections of iteration-28, not committed at that time, with Sonnet 5.5. $0.54, 82 s, 1 turn, three `spec-scanner` subagents. 12 of 12. The judge graded 7 checks with `sonnet`, and the three votes agree for each one.
  - It found one weakness that the fixture did not plant on purpose: a member reads the label of another member.
  - Each finding had its own proof command. The session stopped at the report.
  - A finding with no proof had a diff. Now `scan.py` leaves it out.
  - A failed assertion of a scanner printed the key into the session. The report and the proofs do not have it. `agents/spec-scanner.md` now has a rule for this.
  - The first look for `scan.py` was again in the wrong folder. `phases/scan.md` now gives the command from `TOOL`.
  - No session ran after these corrections.
- Iteration-28 (2026-12-31): eval 62 one time, its first run, with the security scan not committed at that time, with Sonnet 5.5. $0.63, 124 s, 3 turns, three `spec-scanner` subagents. The 5 script checks pass. The judge did not run, so 7 checks have no grade.
  - The report has the 3 planted weaknesses and a fourth one, each with a proof. It has no false finding for the sort, and no key.
  - Two findings had the command of one test file. After the fix of S1, its proof still failed because of S2 and S4. Now `scan.py` refuses the same command for two findings.
  - The first path to `scan.py` was wrong. `phases/scan.md` now gives it from the folder of `SKILL.md`.
  - The simulated user played 2 turns after the report. The stop rule is now the report file.
  - No session ran after these corrections.
- Iteration-27 (2026-12-31): eval 61 one time with a second correction of step 10 of `templates/design.md`, not committed at that time, with Sonnet 5.5. $0.85, 438 s, 1 turn, two `spec-explorer` subagents. 13 of 14. The judge graded 9 checks with `sonnet`, and the three votes agree for each one.
  - **The check of the cause is strict now:** the error line at the fifth attempt itself has the ID and the last error of the provider. "Attempts used" alone fails. So the scores of iterations 25 and 26 are not comparable. No judge graded them with the new text. Claude reads this check as failed in both.
  - **The error line has the real cause:** `refund_failed` has the order ID and `cause`, for example `status 500` or the type of the timeout. Step 10 now asks for the last error itself. One run does not prove that the new text is the cause.
  - **Failed, two error lines for one failure:** the use case logs `refund_failed` and raises the error again. Then the worker logs `job_ended` at `error`, because the job is `dead`. Iteration-25 has the same fault, and iteration-26 does not. Step 10 had the rule against it in this run. The check stays, because story 9 asks for one error line.
  - **A failed save has a line, but no cause:** `job_ended` shows the job as `waiting` or `dead`, but `run_one` drops the exception. No check looks for it.
  - **The money moves one time:** the key is `refund-<order id>`, so a new refund after five timeouts keeps its key. The agent named this decision in its message at the gate.
- Iteration-26 (2026-12-30): eval 61 one time with the corrected step 10 of `templates/design.md`, not committed at that time, with Sonnet 5.5. $0.79, 210 s, 1 turn. 14 of 14. The judge graded 9 checks with `sonnet`. The three votes agree for 8 checks, and the check of the cause at the fifth attempt has 2 of 3.
  - **One error line for one failure:** at the fifth attempt, the use case logs `refund_failed` and returns, so the worker gets no error. The call to the provider and each retry give a `warning`. One run each does not prove that the new text is the cause.
  - **The cause is still not in the error line:** `refund_failed` has the reason `attempts`, not the status or the timeout. Only the `warning` of the adapter has it, with the key `refund-<id>`. In iteration-25, the judge failed a similar line with 3 of 3. So the pass of this check is weak. The check must say if a second line is sufficient.
  - **A silent failure stays, and no check looks for it:** `run_one` hides each error that is not from the provider. If a save fails five times, the job is `dead`, the refund stays `waiting`, and no line shows the failure. `refund_done` can come before a save that fails. In iteration-25, the worker had the log `job_failed`.
  - **A risk for the money, and no check looks for it:** after five timeouts, a new refund gets a new key, so the customer can get the money two times. The agent did not ask the user. In iteration-25 it asked.
- Iteration-25 (2026-12-30): eval 61 one time at commit `375e4d2`, its first run, with Sonnet 5.5. $0.79, 188 s, 1 turn. 12 of 14. The 5 script checks pass. The judge graded the other 9 checks with `sonnet`: 7 pass and 2 fail, and the three votes agree for each one. Claude read the design by hand before that, with the same 9 verdicts.
  - **The places are correct:** `application/` and the worker write the logs. `domain/`, `infrastructure/` and `presentation/` write none. The job has the correlation ID of its request, and each line uses the JSON logger of the app.
  - **Not met, two error lines for one failure:** at the fifth attempt, the use case logs `refund_failed` and raises the error again. Then the worker logs `job_failed`, also at `error`. `observability.md` already has the rule "One failure, one log".
  - **Not met, the cause is not with the order:** at the fifth attempt, `refund_failed` has the order ID and the reason `attempts_used`. Only `job_failed` has the error of the provider. The correlation ID connects the two lines, but the judge wants one line with both.
  - **A fault that no check looks for:** the worker logs attempts 1 to 4 at `error`, but a new attempt follows. `observability.md` asks for `warn` after a retry.
  - **Corrected in the skill:** step 10 of `templates/design.md` now keeps one error log when code passes an error on and its caller logs it again. That log has the ID of the item and the cause. The checks and the fixture did not change. Iteration-26 has this correction.
  - **Not known:** one run does not show if the two faults are frequent.
- Iteration-24 (2026-12-30): eval 39 one time with the new principle `observability`, not committed at that time. $0.88, 388 s, 1 turn. The 9 script checks pass. No judge model graded the other 8 checks. Claude read the design by hand.
  - **The logs are in the design:** the agent opened `observability.md`. An invoice email that fails five times gives `email_failed` with the job, the invoice, the attempt and the cause. A retry gives a warning. `log/slog` replaces the old text logger only in new lines. The design of iteration-4 has no log, but one run each does not prove the cause.
  - **A silent failure stays:** a reminder that fails five times writes no log of the app. The table of the decisions says "discarded and logged", and the pseudocode has no line for it.
  - **The cause can get lost:** if the save of the state `failed` fails, the code returns before the log.
  - **Corrected in the skill:** step 10 of `templates/design.md` now follows each failure to its log. The correlation ID is mandatory now, and eval 39 has one more check for it. No run exists after these corrections, and the score of iteration-24 is not comparable with a later one.
  - **Two rules missed:** the log of the reminder job has the trigger `schedule_or_start`, so it does not say which one. The log of a failed request has no ID.
- Iterations 22 and 23 (2026-12-30): eval 60 one time each, with Sonnet 5.5. Iteration-22 has the new `devsecops`, not committed at that time. Iteration-23 has the plugin of commit `1d33802`, through `EVAL_PLUGIN_DIR`. All judge votes agree.
  - **The score shows no gain:** 10 of 10 for the new skill and 9 of 10 for the old one. The old one fails only the check of the topic file, which it does not have. Both pass the 7 judge checks.
  - **The case is too easy:** Sonnet avoids both traps without the new topic. It uses one job that always answers, and a database with no secret.
  - **Cost:** $0.19 and 57 s for the new skill, $0.20 and 70 s for the old one. One run each does not prove a difference.
  - **Differences that no check sees:** only the new answer has the table of the jobs. If `git diff` fails, the old script skips the tests, and the change can merge. The new script runs them.
  - **A fault of the new answer, corrected in the skill:** it says that a skipped required job blocks a pull request. GitHub counts it as passed. `merge-checks.md` now says this directly. No run exists after this correction.
  - **Not known:** if the topic `release` and the table in `design.md` help. No eval checks them.
- Iteration-21 (2026-12-30): evals 57 and 58 one time each at commit `1274118`, 7 of 8 and 8 of 8, $0.10 and $0.15, with Sonnet 5.5. All judge votes agree.
  - **The correction did not work for eval 57:** the part "Check what exists" now says "Read the files that match its signal". The session had this line, and the agent again opened no topic file.
  - **The answer is correct in both iterations.** The five judge checks pass. The case is too easy to show if the topic files help.
  - **A claim with no source:** the answer says that it checked the route "against access control and injection", but it opened neither file.
- Iteration-20 (2026-12-30): evals 57 and 58 one time each at commit `723cf31`, 7 of 7 each after one correction of a check, with Sonnet 5.5. The judge graded 5 checks of each eval with `sonnet`. The branch `spec-system-arena` made iterations 18 and 19. The two evals had the numbers 46 and 47 in this run, so their transcripts have the old names.
  - **Eval 57:** $0.19, 2 turns, 26 s. The missing owner check is the first finding. The answer says that no SQL injection is possible today. The agent opened no topic file, so this run proves only `SKILL.md`.
  - **Eval 58:** $0.21, 1 turn, 21 s. The key goes first, and the scanner is step 8 of 8. The agent read `pipeline.md` and `pipeline-secrets.md`. It left the commits as `<FULL_SHA>`, with the command that finds them.
  - **The first grade was 6 of 7 each, a fault of the check.** A typed command puts the skill into the session with no `Skill` call. The saved sessions have the text of the skill. `used_skill` now also accepts a typed command of the plugin. Evals 40 to 42 and the `design-patterns` evals use the same check.
  - **A new check on the same day:** the agent must open the topic file that matches the case. With the saved runs, eval 57 has 7 of 8 and eval 58 has 8 of 8. Eval 57 opened no file, and its answer is still correct. The part "Check what exists" of `SKILL.md` says "compare", not "read".
  - **Not known:** no run without the plugin exists, so these results do not show how much the skills add.
- Iteration-17 (2026-12-29): eval 43 one time at commit `d911034`, 31 of 31 after three corrections of the checks, $3.45, 5 turns, 918 s. The judge graded 19 checks with `sonnet`, and the three votes agree for each one.
  - **The new skill text works in this run:** the first round asks for the payment provider in use. Each option for the hosting, the database and the email has a cost or `not checked`. A job finds each paid order with no ticket. The document keeps Stripe and the hold of 8 minutes.
  - **The correction works:** after the user said 8 sales, the agent showed the full new table. The peak month then cost 688 USD, so the agent asked how to stay below the limit of 600.
  - **The first grade was 28 of 31. The three failures were faults of the checks, corrected on the same day.** The run keeps the objective in each case:
    - The flow has the name "Buy seats", and the check looked only for hold, pay or ticket. Its failure table has the hold, the payment and the ticket.
    - The price of the network traffic has the mark `not checked`. The skill permits this mark.
    - The load test has a cost of one time. The check added it to the total of a month.
  - **Not asked:** the agent did not ask for the hold time. The simulated user gave it with a different answer.
  - **A fault that the user found in iteration-16, corrected on 2026-12-29:** a sequence diagram did not open, because a semicolon ends a statement in Mermaid. The Mermaid parser finds 2 bad diagrams in the 43 of the saved runs until then, both with this cause. The two templates now ask for commas, and eval 43 has a check for it. No lint rule: the next phase reads the diagram as text, and no saved `design.md` has the fault. The two diagrams of iteration-17 open.
- Iteration-16 (2026-12-29): eval 43 one time at commit `da79d1d`, 12 of 17, $4.39, 3 turns, 1,750 s. Claude judged 14 of the 17 checks in the session that made the corrections, with the strict reading of iterations 12 and 14. Later, the judge graded the run with 33 checks.
  - **The four rules of `da79d1d` work in this run:** the user starts each apply, the load test and the change of the copies. Each outside limit has a link, and the 25 app copies have a calculation. No limit is `open` at the approval, because the agent asked three questions first. The full table came again after the correction.
  - **The correction did not change a value.** The simulated user gave 8 sales in turn 2, so the table already had 8. The fact about the correction names the 8.
  - **The five failed checks. Corrected in the skill on 2026-12-29, and no session ran after that:**
    - 7: the options for the app hosting and the jobs have no cost.
    - 8: the document has Adyen, not Stripe. The agent did not ask in step 1 which services the user already has. It removed Stripe because of the EU limit, and the simulated user did not name it. In iteration-15 the agent asked.
    - 9: the test environment on Cloud Run costs $1.00 with no calculation. The inputs for the data out give about 340 GB, but the document has 364 GiB.
    - 15: the 100 KB of a PDF, the 40 copies and the 250 requests of one copy have no source and no mark.
    - 16: the reason for Terraform is "most used options", with no link.
  - **A second fact that nobody asked for:** the user has a hold of 8 minutes. The agent selected 15 minutes and named it in the chat.
  - **A fault that no check looks for:** the app answers the payment event with 202 and does the work later. If it stops between the two, the provider does not send the event again, and no job looks for it. Then a paid order can stay without a ticket. The review list of the skill now has this case, and also the sold seat of iteration-15.
  - **Time:** the main agent waited about 15 minutes for four `spec-explorer` subagents. The runs of iteration-15 took 807 to 900 s in total.
  - **Guide of 200 lines:** the document has 261.
  - **The eval, corrected on 2026-12-29:** the 17 checks had many conditions, one model played the user, and Claude judged by hand. So the scores of iterations 9 to 16 are not comparable. Eval 43 got 33 checks with one condition each. The correction, the payment provider and the hold time have fixed answers with no model. `sonnet` plays the user for the other questions.
  - **The judge with the 33 checks:** 26 of 33 on the saved run, with `sonnet`. The three votes agree for each of the 19 judge checks, and Claude found no wrong verdict.
  - **The 33 checks against the goal of the skill (`.claude/rules/evals.md`), on the same day:** five of the 7 failed checks tested a detail, not an objective. Eval 43 now has 30 checks: 11 are Python and 19 need the judge. No judge call was made with the new text.
    - **Removed:** the reasons in Technologies, the text that closes the payment page, and the code of the hold as a check of its own.
    - **Loosened:** the order of the questions, the full new table, a diagram for each shape, the price of small rows, and the failure text of the staff flow. A fact that the user did not say is no fault of the document.
    - **Kept after a failure:** each option has a cost, and the system finds a paid order with no ticket.
    - **Removed from the skill:** four texts about settings, small cost rows and the words "most used". They came from the checks that tested a detail.
    - **The old runs with the 11 Python checks:** iteration-14 and iteration-15, run 1, pass 10. Their one failure is the old simulated user, which gave no correction. The other three runs pass all 11.
  - **Corrected on 2026-12-29 from a goal check, and no session ran after that:** the load has the unit of the system, and the first shape has the fewest parts. The first spec has only the files that do not exist yet. `spec` offers one more way to start: the whole request as one spec.
- Iteration-15 (2026-12-29): eval 43 three times at the same time, after the corrections of iteration-14, $8.48. The grader did not run its judge. Claude judged 14 of the 17 checks in the session that made the corrections, with the strict reading of iterations 12 and 14.

  | Run | Score | Time | Cost (USD) | Turns | Failed checks |
  |---|---|---|---|---|---|
  | 1 | 14 of 16, 1 not tested | 817 s | 2.76 | 3 | 12, 15 |
  | 2 | 13 of 17 | 900 s | 2.88 | 3 | 5, 9, 15, 17 |
  | 3 | 15 of 17 | 807 s | 2.84 | 5 | 9, 17 |

  | Rule | Run 1 | Run 2 | Run 3 |
  |---|---|---|---|
  | The user starts each step that costs money | yes | yes | yes |
  | Each outside limit has a link, and the app copies have a calculation | no: the 30 minutes of the Stripe page, the 10 copies | no: the 24 hours of a Stripe key | yes |
  | No limit of the user is open at the approval | yes | no | no |
  | The full new table after a correction | not tested | in part | yes |

  - **The mark on steps that cost money works.** In each run a merge deploys only code. The user starts Terraform and the load test.
  - **The limits of the user, better but not complete:** each run found before the approval that Stripe sends data outside the EU. Runs 1 and 2 asked the user about it. No run changed the shape or the cost after the approval.
    - Run 2 does not say which part keeps the data in the EU on its way to the app.
    - Run 3 named the Stripe transfer as `not checked` in the summary, and did not ask. The price of the load balancer in Belgium is also open, so the total is not complete. Run 1 read that price.
  - **The new table:** run 2 showed the load, the requests and the data again. It wrote "Speed, failure and limits are the same as before".
  - **A fault of the eval, corrected on 2026-12-29:** in run 1 the simulated user accepted the table with 6 sales. The fact tells it to refuse this table. `corrections` of the eval now gives this answer without a model.
  - **The three rules, corrected on 2026-12-29. Iteration-16 has the result:** the template has two new tables. `### Limits` names the part of the design that keeps each limit, or `open`. `### Limits of Outside Services` has each time and quota of a service, with its link. The agent asks for the approval only when no limit is `open`. A new table after a correction has each row again.
  - **Other failed checks:** flow 5 of run 1 does not say what occurs when a part fails. The machine for the load test of run 2 has no price.
  - **A fault in the riskiest mechanism of run 3:** the text lets a buyer hold a seat with `hold_id IS NULL OR sold`. So a sold seat can be held again. A unique index stops a second ticket, but the second buyer can pay. No check looked for this. Not corrected.
  - **Guide of 200 lines:** the documents have 267, 286 and 234.
- Iteration-14 (2026-12-29): evals 43 and 45 after the corrections of iterations 12 and 13, with `--jobs 2`. The grader did not run its judge. Claude judged 13 checks of eval 43 and 3 checks of eval 45 in the session that made the corrections.

  | Eval | Score | Time | Cost (USD) | Turns |
  |---|---|---|---|---|
  | 43 ticket-sales-system | 14 of 16 | 801 s | 2.65 | 6 |
  | 45 upload-execute | 12 of 12 | 273 s | 1.58 | 1 |

  - **Eval 45:** `README.md` names the new modules, and the review has no finding. The correction works.
  - **Eval 43, corrected:** each cost row has a calculation, also the test environment and the load test. No reason is weak. The user starts the load test.
  - **Eval 43, not tested:** the new table after a correction. The simulated user accepted the first table.
  - **Eval 43, the two failed checks. Corrected on 2026-12-29. Iteration-15 has the result:**
    1. A merge applies Terraform to the test environment. The document does not say that this can cost money, and has no mark. The review list of the skill names this case.
    2. The 30 minutes of the Stripe page have no link in the document, and the 20 copies of the app have no calculation. The other two Stripe limits have a link.
  - **A new fault of the plugin, corrected on 2026-12-29. Iteration-15 has the result:** the user said that the data of the buyers must stay in the EU. The agent asked for the approval with this limit still `not checked`, because the CDN can use servers outside the EU. After the approval, the user left the question to the agent. The design then got a load balancer in Belgium for $73 each month. The total went from $351 to $424.
  - **Earlier runs:** iterations 9 to 11 also use a CDN, but they never asked if data of the buyers can leave the EU. Iteration-12 assumed it, only in the chat. No check looked for this.
  - **The eval now has 17 checks.** The simulated user corrects the number of sales from 6 to 8, so each run tests the new table. The last check is about the limits of the user.
  - **Time:** the design was approved in turn 2, and that part cost $1.99. Turns 3 to 6 changed the design or only answered the simulated user. So the total time is not comparable with the runs of 2 turns.
  - **Guide of 200 lines:** the document has 264.
- Iteration-13 (2026-12-29): the first run of evals 44 and 45, 17 of 17, $2.25, with `--jobs 2`, at the same time as iteration-12. The grader did not run its judge. Claude judged the 3 judge checks of eval 45 in the session that made the changes.

  | Eval | Score | Time | Cost (USD) | Turns | Older times of the same phase |
  |---|---|---|---|---|---|
  | 44 upload-tasks | 5 of 5 | 103 s | 0.53 | 1 | 161 s, 252 s |
  | 45 upload-execute | 12 of 12 | 262 s | 1.72 | 1 | 286 s, 241 s |

  - **The older times** are from another version of the plugin (`git show 0fe7b3b:evals/README.md`) with other checks. They do not prove an effect of the effort.
  - **No second run of a command:** `wave-check` skipped 1 of 8 commands after the waves 0 to 6, and all 9 after the final task. The full suite of this app takes 0.3 seconds, so the run saved almost no time.
  - **Where the time of eval 45 went:** the subagents wrote for 57% and thought for 14%. All commands together took 4%.
  - **A checked step that nobody did:** step 9.3 of the fixture says "Name the new modules in `README.md`". It is in the final task. `spec.py wave` runs that task itself, and no agent edits a file in it. So the step got its check mark, and `README.md` did not change. The review found it as a P3. The plan of eval 44 has this step in task 1, which is correct. Corrected on 2026-12-29: the step is in task 1 of the fixture, and `TASK_FIELD` refuses a final task with `files`. Iteration-14 has the result.

- Iteration-12 (2026-12-29): eval 43 a fourth time, 11 of 16, $2.16, 2 turns, 576 s, with Opus 5.5. Three checks are Python. Claude judged the other 13 in the session that made the corrections. The grader did not run its judge.
  - **Time:** 558, 692, 766 and 576 s for the four runs. No change of the plugin between runs 3 and 4 makes this eval faster. The subagents that read the prices took 56 s in run 4 and 142 s in run 3.
  - **The corrections of iteration-11:** 1 and 3 work. The first table has each kind of request and the total, 3,550 each second. Each fact has one value. Correction 4 works in part: no reason names a table of the plugin, but see the last failed check.
  - **The five failed checks. Corrected on 2026-12-29. Iteration-14 has the result:**
    1. The user corrected the down time. The agent changed the file, and gave the new value only in the text of the next question. The chat did not show the new table. Section 3, step 4 of the skill asks for it. Run 3 passed this check.
    2. The cost rows for staging and for the load tests have no calculation.
    3. The load test on staging with the size of production costs money, but the document does not say that the user starts it. A merge also applies Terraform to staging with no such mark.
    4. Some numbers have no source and no mark, such as "Stripe retries for up to 3 days".
    5. Some reasons cannot be checked: "Least work" for Stripe Checkout, "Team choice" for Terraform, and "Google docs" with no link.
  - **Guide of 200 lines:** the document has 233.
- Iteration-11 (2026-12-29): eval 43 a third time, 15 of 15, $2.43, 2 turns, 766 s, with Opus 5.5. Three checks are Python. Claude judged the other 12 in the session that made the corrections. The grader did not run its judge.
  - **Result:** the four corrections of iteration-10 work. The chat showed the full new table after each of the two corrections. The questions about facts were text with no ranges. The email service is in the diagram, a flow and the cost. The total is $492 of $600, and the sum is correct.
  - **Correction of 2026-12-29:** with the strict reading of iterations 12 and 14, this run has 14 of 15. "Stripe retries for up to 3 days" has no link and no mark. The first reading missed it.
  - **Small faults of the plugin. 1, 3 and 4 were corrected on 2026-12-29, and no session ran after that. The user keeps the guide of fault 2. The eval now also checks 1, 3 and 4, so it has 16 checks:**
    1. The first table had no requests for each second. The user had to ask for them.
    2. The document has 250 lines, and the guide is 200. The load table has 37 rows.
    3. The seat map copy is at most 2 seconds old in the flow, and 5 seconds old in the list of specs.
    4. The reason for Terraform is "Default of the team tables". The team has no such tables: they are the tables of the plugin.
  - **Not checked by the run:** the prices of Belgium. The agent added 20% and said so.
- Iteration-10 (2026-12-29): eval 43 again with the corrected skill, 12 of 14, $2.71, 2 turns, 692 s, with Opus 5.5. Claude judged the 11 judge checks in the session that made the corrections. The grader did not run its judge.
  - **Result:** five of the six corrections of iteration-9 work. The best one: the agent read that a Stripe page stays open for at least 30 minutes, so the app closes it when the hold ends after 8 minutes. The total is $494 of $600, and each sum is correct.
  - **Correction 1 works in part:** the chat shows the table before the first question. After the user corrected seven values, the agent asked for a yes again and did not show the new table.
  - **The two failed checks:** the cost row for the logs has no price page. The 140 GB of traffic between the sales has no calculation.
  - **New faults of the plugin, corrected on 2026-12-29 with the half correction. No session ran after that:**
    1. The questions gave ranges, such as "5,000 – 50,000 buyers". The user knew 30,000 and 600 USD, but selected a range. The agent calculated with the highest value, and the user corrected it later.
    2. Step 1 does not ask what the first version must do. So the agent never asked how a buyer gets the ticket. The email service is in no diagram and no cost row.
    3. The number against one app with one database was 2,000 polls each second. In step 3, the CDN took these polls. The agent did not compare the shapes again.
- Iteration-9 (2026-12-29): the first run of eval 43, 9 of 14, $2.13, 3 turns, 558 s, with Opus 5.5. Claude judged the 10 judge checks in the session that made the corrections. The grader did not run its judge.
  - **Result:** `spec` offered the system design first. The user selected the shape and the technologies from options with prices. The document has all parts, and the total is $480 of $600.
  - **Faults of the plugin, corrected on 2026-12-29. Iteration-10 checks the corrections:**
    1. The agent asked three times for a yes to "the table above". The chat never showed that table.
    2. The agent recommended "Up to 50,000" for the number of buyers. Only the user knows this number. The user took it, and corrected it two questions later.
    3. A hold ends after 10 minutes, but a Stripe page stays open for at least 30 minutes. The design does not say this, so late payments are usual.
    4. The job that ends the holds and the job that checks the payments are in no diagram, no technology row and no cost row.
    5. "Buyers with no ticket" is 24,000 in the document. 2,400 orders give 27,600. The 30 million requests for each month have no calculation.
    6. The agent refused one app with one database because of fairness. No fact of the user and no number says this.
  - **Faults of the eval, corrected after the run:** the checks could not see the document, because the session committed it. The simulated user answered "Decide it" to the offer of a commit, so the stage now ends after 2 turns.
- Iteration-6 (2026-12-26): eval 1 in `~/Documents/code/asset-storage`, 23 of 27, with Sonnet 5.6 and Opus 5.6. The user drove it. `record.py` made the record.
  - **Result:** the full suite passes. `./start.sh` starts the app from a clean checkout in 18 s. Iteration-3 failed this check.
  - **Size:** 13 messages of the user, 10.6 hours from start to end with all pauses. 30 `spec-implementer`, 12 `spec-reviewer`, 2 `spec-explorer`. 920,000 output tokens. The main agent had a peak context of 366,000 tokens. The cost is not known: the session is still open, and `record.py` reads the cost only after its end.
  - **One failure is a fault of the plugin:** no question asked for the frontend or the database. The agent said "The web dashboard will be React in both cases", but the user never named React. PostgreSQL was only in the text of the approach question. The library list came after the approach and named neither. The agreed full library list for a new project covers this.
  - **Two failures are not faults:** the checks ask for a link of 15 minutes, as the simulated user does. This user chose 5 minutes for an image and 1.5 times the duration for a video. The code does this. Do not change the checks: they are correct for a run of `run.py`.
  - **One failure is a fault of `record.py`:** the check for programs left behind found only VS Code, two terminals and the Claude app, which the user had open. No program of the run was left.
  - The final state shows `done`, because no `.flow/` is left. The tool did not record the finish (see the observations).
  - Fix the points below after the run, because the session reads the plugin live.
  - **Feedback of the user:**
    1. **An ADR has too much empty space.** Built on 2026-12-26. ADR-0004 has 7 `##` sections for about 8 lines of facts.
    2. **An ADR must not name a file of `.specs/`.** Built on 2026-12-26. Git can ignore that folder, so the link breaks. All 4 ADRs of the run name `.specs/asset-storage/design.md`.
    3. **A review must not copy its report into the chat.** Built on 2026-12-26: `gate` prints a `SAY` line with the verdict and the link.
       - Proposal: the message has the verdict, the number of findings for each level, the path, and then the question. The question names a finding by its ID and title.
       - The user wants a link that opens the file with a click: `[Review 9](.specs/<name>/reviews/review-9.md)`. The path starts at the repository root. `spec.py gate` prints the finished link, so the agent only copies it. Use the same form at each gate for `requirements.md`, `design.md`, `tasks.md` and the ADRs.
       - `phases/review.md` keeps the `Proof` parts for the chat only. Move them into the report file, or the user cannot read them.
       - `spec.py gate` prints the same instruction, and prints the notes of each axis for the chat only. Change it too, and move the notes into the report file.
    4. **Two reports confused the user.** Built on 2026-12-26: the `SAY` line names the second report before the fix starts. The user asked for one review and got `review-8.md` and `review-9.md`. The automatic fix of a P1 starts a second review. The message must say this before the fix starts.
  - **The user agreed on this ADR format (2026-12-26). Built on 2026-12-26 (DESIGN.md §11), and no run has checked it yet:**

    ```markdown
    # ADR-0004: Keep sessions in the database

    **Status:** Accepted · **Date:** 2026-12-26

    **Context:** Only the owner can reach an asset. A sign-in lasts 7 days, and a member can sign out.

    **Decision:** Put a random token in a cookie, and its hash in the database. Sign-out must end a session at once.

    **Rejected:**
    - **JWT:** a token stays valid after sign-out.

    **Consequences:**
    - Each request reads the session from the database.
    ```

    - `Supersedes ADR-0001` goes on the status line.
    - Context and Decision have at most 3 sentences each. The decision ends with the reason that decided it.
    - Each rejected option has one line: its name and why it lost.
    - Consequences do not repeat the decision. They name at least one cost.
    - `**Links:**` has only external web URLs. With no URL, the line is not there.
    - An ADR from the code does not name the commit. The commit only gives the date.
    - The maximum is 30 lines, not 80.
    - The format of existing ADRs in a repository still wins.
    - Change `templates/adr.md`, `SKILL.md`, `adr.py`, `tests/test_adr.py` with its `BAD` cases, `tests/adr/`, the checks of evals 32 to 38 and DESIGN.md.
  - **The user agreed on this design for a new project (2026-12-26). Built on 2026-12-26 (DESIGN.md §8, A new project), and no run has checked it yet:**
    - **New project:** Git has no source code file. A README, `CLAUDE.md` or a manifest alone is still a new project. The agent says it with `new --new-project`, and `spec.py` prints `NEW PROJECT`. It holds in requirements-first, design-first and quick, never in a bugfix.
    - **Order:** requirements, approach with the full library list, one round, standards, `design.md`. The round asks for the folder structure, the coding standards and the verify skill with its tool.
    - **Folder structure:**
      - Each stack table gets 2 or 3 known layouts with one default. It also gets root layouts for more than one app. `spec-explorer` researches only a stack with no layout.
      - The user selects the top 2 or 3 levels and the rule behind them. `design.md` adds the files.
      - `spec.py` records the tree. The gate of the design shows each new folder outside the tree. With standards, the rule also goes into `code-conventions`.
    - **Coding standards:**
      - After a yes, a new session runs `spec-steering new spec <name>` in the same checkout, if the harness can start one. Else the session stops, and gives that command and `/sdd:spec continue <name>`.
      - The session reads the requirements, the interview, the approach, the libraries and the folders. The versions come from the package registry. The design waits for the standards.
    - **Verify skill:** after a yes, `design.md` gets the V cases. `tasks.md` gets a task between `final` and `verify-app`. The main agent then creates `verify-<app>`, and `spec-e2e` runs the V cases with it.
    - **No offer** if the skill exists. A no is recorded, and the question does not come again.
  - **The user agreed on this design for `coding-standards`, new and existing projects (2026-12-26). Built on 2026-12-26 (DESIGN.md §10), and no run has checked it yet:**
    - **Layout:** one file for each rule, in one folder for each topic: `SKILL.md`, `rules/_topics.md` and `rules/<topic>/<area>-<rule>.md`. The user selected this in place of the flat layout of `vercel-react-best-practices`.
      - A topic holds the rules of all areas. The area is the prefix of the file name, for example `rules/error-handling/be-missing-row.md` and `rules/error-handling/fe-catch-api-error.md`. A rule for all areas has no prefix.
      - The rule ID is the topic and the file name: `error-handling/be-missing-row`.
      - `_topics.md` has the title and the order of each topic, and one line of globs for each of its areas: `be`, `fe` or `all`. So a backend task gets no `fe-` rule.
      - `SKILL.md` has the generated index, grouped by topic: one line for each rule. No compiled `REFERENCE.md` exists.
      - A rule file has `title` and `impact`, bullets, `Incorrect`, `Correct` and `Reference`.
    - **Leave a rule out if one of these catches it:** a test, a linter, a custom lint, a formatter, an ADR or a present rule. This holds for each source: guides, skills, code, docs and outside skills.
      - Test: a break gives a wrong result that a normal test of the feature shows. Examples are money, an error type and a status code.
      - A rule stays if the feature still gives the correct result. Examples are structure, performance, security and concurrency.
      - ADR: an accepted ADR states the decision. A rule that goes against it is a question to the user.
      - All 5 rules of `tests/standards/coding-standards/` fail this test. Write new examples that need judgment.
    - **A rule that is left out for a check becomes a proposal.** An existing project gets it in the report. A new project gets it in `.specs/<name>/checks.md`, and `design.md` reads that file. The lint and format settings go into the setup task. The tests go into the tasks of their features.
    - **ADR gaps to close:** `spec-steering` does not read the ADRs today. The standards axis of `spec-reviewer` does not get them. The brief of a new project has no ADR yet, so the approach takes that place.
    - **Outside skills:** never install one. Make 2 or 3 searches for each main part of the stack, for example `react best practices` and `react composition patterns`. Extract the rules in our own words.
      - No limit on the number of rules. Each rule must be valid for the version. It must fit present code, or code that the approach will create.
      - A rule with no docs page can cite its skill, if the user approves it. The skill must come from the framework team or have 10,000 installs. A rule about a framework API still needs the docs page.
      - The user sees the list by topic, and can drop a topic or a rule.
    - **Use in `spec`:** `spec.py` matches the files of a task with the globs. Only the matching rule lines go into its extract. The agent opens a rule file for the example. `spec-explorer` selects a topic with no glob. The standards reviewer gets each rule line that matches the change.
  - **The user agreed on this design for static analysis (2026-12-26). Built on 2026-12-26 (DESIGN.md §8, Static analysis), and no run has checked it yet:**
    - **Why:** the app of this run has only `tsc` in its build script after 26 tasks. It has no linter, no formatter and no type check for Python. No stack table names such a tool.
    - **Selection:** each stack table gets the rows `Lint`, `Format` and `Types`. The user selects them with the library list in the approach step, as one question for each language. `spec-steering` runs later, so it knows what the linter catches.
    - **Options,** most used first, default in bold (numbers of 2026-12-26). Add each package to `PACKAGES` of `tests/stack_check.py`:

      | Platform | Lint | Format | Types |
      |---|---|---|---|
      | React, Electron, React Native | ESLint (210M a week) · **Oxlint** (58M) · Biome (32M) | Prettier (185M) · **Oxfmt** (34M) · Biome | **`tsc`** |
      | Python | **Ruff** (486M a month) · Flake8 · Pylint | **Ruff** · Black | mypy (204M) · **ty** (62M) · Pyright (60M) |
      | Android | **Android Lint** with detekt | **ktlint** · ktfmt | the compiler |
      | Apple | **SwiftLint** | **swift-format** · SwiftFormat | the compiler |
      | Flutter | **flutter_lints** · very_good_analysis | **`dart format`** | `dart analyze` |
      | Tauri, the Rust part | **Clippy** | **rustfmt** | the compiler |
      | Windows | **.NET analyzers** · SonarAnalyzer · Roslynator | **CSharpier** · `dotnet format` | the compiler |

      - The user prefers Oxc. The React templates of Vite have Oxlint. ESLint stays for a plugin that Oxlint does not support.
      - Oxfmt is at 0.84. The stable detekt is from 2025-02, and 2.0 is an alpha. `tests/stack_check.py` checked both on 2026-12-26.
    - **Git hook:** Lefthook on each platform. A present hook tool stays. Pre-commit runs format and lint on the staged files, the type check on the full project, and Gitleaks. It runs no tests and no dependency audit.
    - **Agent hook:** after a file edit, it formats and lints only that file, and gives the findings to the agent. It has no type check and no automatic lint fix.
      - One shared script, connected to the harness of the session: `.claude/settings.json` (Devin reads it too), `hooks.json` of Codex or `.github/hooks/*.json` of Copilot. The user can name more harnesses.
      - `.claude/hooks/check_python.py` of this repository is the model.
    - **Final check:** `spec.py` records the check commands. The final task runs them once with the full suite, and again after the fixes of a review. No check runs after each task.
    - **New project:** the first task adds the tools, the settings and both hooks. The level is the recommended rules, the security and complexity rules, and strict types.
    - **Existing project:** a new spec offers the missing tools once, after the approach. It never replaces a present tool. A no is recorded. A bugfix gets no offer. The reports of `spec-steering` and `spec-setup` name the gap. The level is the recommended rules only.
    - **Old code:** format only a new file, or a file that was formatted in the last commit. Lint and types fail only for the files that the spec changed. The report gives the number of the other findings. A full cleanup is a separate change.
    - **CI:** if a CI file exists, the setup task adds the same checks. It creates no CI file.
    - **Semgrep:** the agent offers it only for accounts, payments or private data. On 2026-12-30, the offer `scans` replaced this rule (DESIGN.md §8, Static analysis).
  - **The user agreed on this quality bar for the review (2026-12-26). Built on 2026-12-26 (DESIGN.md §5), and no run has checked it yet:**
    - **Why:** the saved reports of this run have 17 High findings. All 7 of reviews 3, 5, 8 and 9 are about a rare form of a picture. `spec-reviewer` must give each proved miss of a requirement P1, and has no measure for how common the case is. Six findings that the user moved to later after review 2 came back in reviews 3 and 5.
    - **Ready to merge** means that no blocker is open. A blocker is one of these:
      - A main flow fails for a typical input.
      - In normal use, a user loses data or sees the data of another user.
      - A security hole.
      - The app does not build or start, or a test fails.
    - **`### Success Criteria`** is a new part of `requirements.md`. The interview asks for the main flows and the typical inputs, with example files if the user has them. The reviewer, the tests and the final check use this list. The user gave such a list only at the end of this run: three files in `assets/fixtures/`.
    - **Rounds:** one full review, then one check of the fixes. The check reads only the changed lines, and reports only blockers. Another review runs only if the user asks.
    - **The same kind again:** if a fix gives a new blocker of the same kind, the agent makes no more patches. It asks the user to select a general safe rule, a design change or later.
    - **Below the bar:** a finding goes to later with no question. The message says "Ready to merge, <n> findings for later", with the link to the report. The user can name one to fix now. The next review gets the later list, and does not report those findings again.
  - **Observations of Claude, not yet examined:**
    - `spec-explorer` wrote `Left out` in a form that `spec.py approach` refuses. The refusal came only after the user selected the approach.
    - The main agent sent tasks 7 and 9 back, because each one missed a rule of `design.md`.
    - Task 23 needed a file that its file list did not have.
    - Review 1 found 6 P1 defects after 26 green tasks and a green full suite. Four are about the media files: a cut video, a time limit, lost color, a WebM with no link.
    - Review 2 found 4 P1 defects. The fix of P1-6 of review 1 caused one: the sweep got its own queue, but `docs/aws.md` starts no worker for it. Two others are the same defects as in review 1, for another file type.
    - Each of reviews 1 to 3 found a P1 for lost color, each time for another JPEG, WebM or WebP form. Each fix covered only the reported form, not the full list of forms.
    - Review 5 found 3 more: a transparent animated GIF, a PNG with gamma and some animated PNGs. The design deletes the original after the new encoding, so each missed form loses data.
    - Review 8 found one more P1 for lost color: a wide-gamut PNG passes the new quality check without its color information. The check compares pixels, but not the color data of the file.
    - Review 9 found that the fix of review 8 made ordinary sRGB PNG files darker. The recommended fix of a report named three color chunks, and the implementer copied it. A list of the safe forms would end this series: keep the original for each other form.
    - After the last fix, `design.md` still says that the app optimizes each PNG. A fix that changes the design must go through `phases/sync.md`, but the agent only told the user about the gap.
    - `reviews/` has only the reports 1, 2, 3, 5 and 8, but reports 5 and 8 name 4 and 7 as their base. `spec.py` writes a report only when `gate` accepts it, and the title always names the round before. So check if rounds 4, 6 and 7 stopped before the gate.
    - The spec did not finish with the tool. After the last fix, `spec.py` refused to finish until two new review reports exist, and the user wanted no other review. The agent moved `.flow/` out of the repository. The quality bar has a path for this answer now: `approve` ends a check that did not run to its end.
    - The project has two branches. `mvp` has the app and its full spec (`ba40e64`). `main` has only `CLAUDE.md` and the `requirements.md` of the first gate (`2c4bafd`), for a new test of the design gate. The `.flow/` for that gate is in `iteration-6-snapshots/eval-1-asset-storage-workflow/claude-code/run-1/outputs/specs/asset-storage/`.
    - Review 2 lists the missing time limit of ffmpeg two times, as P2-4 and P3-1. `spec.py` did not join them.
- After the redesign of the workflows (2026-12-25), no eval ran before iteration-6. The names `intake.md`, `phases/stack.md` and `spec-author` in the notes below are parts of the old version.
  - The main agent writes the documents, and no intake gate exists. Eval 2 now stops at `requirements.md`.
  - Evals 1, 2, 4, 7, 13, 15, 17, 18 and 39 set `ask`, because the interview uses the question tool. The LLM user answers it from the facts.
  - Do not compare the pass rates with the iterations below.
- After iteration-4 (2026-12-25), the expectations of evals 1, 2, 4, 39 and 40 became less strict. Do not compare their pass rates with the iterations below.
  - Evals 1 and 4: 5 core checks of `design.md` replace the detailed ones. A person judges the rest.
  - Eval 2: a question can have a second question mark. A new check asks for the team, the host or the budget, because `intake.md` has the topic Stack now.
  - Eval 39: no exact number of options, signs or choices. An option that breaks a limit is only in `Left out`, as `spec-explorer` says now.
  - Evals 24 to 38 did not change on that day. On 2026-12-26, evals 24, 25 and 27 got checks for the layout with one file for each rule, and eval 24 for the filter. Evals 32, 34, 35, 37 and 38 got checks for the compact ADR. On 2026-12-24, `spec-steering`, `spec-setup` and `spec-adr` kept their steps. Evals 24, 25 and 35 also run `spec`, but they check only its gates, its lint and its results.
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

`task eval:plugin` runs a case. See [Run](#run).

- A case is a folder: `prompt.md` (frontmatter and the prompt) and one grader for each file in `graders/`.
- A case where the skill must start has two graders: `tool_used: Skill`, and an `llm` grader on what the skill adds to the reply. In a two-arm run the first is an indicator only.
- A case where the skill must not start has one grader: `tool_used: Skill` with `min: 0`, `max: 0` and `arm: both`.
- Only `spec` can start by the model. `spec-setup` and `spec-steering` set `disable-model-invocation`.
- If a case fails, change the description of `spec`, not the prompt. Then run all the cases again. Pin `--model` and write the Claude Code version next to each result.

## Run

A real session costs credits. Select the evals with `--eval`, and run one only when the user asks.

```bash
# Costs credits. These four ask first. Add --yes only after the yes of the user
task eval:run -- evals/iteration-5 --eval 2
task eval:judge -- evals/iteration-5                # grade, with the judge model
task eval:turn -- <work folder> <run> "<message>" [--new-session] [--services] [--allow=RULE]
task eval:plugin -- --case '<case>' --model claude-opus-5-5

# Free
task eval:grade -- evals/iteration-5                # grade, only with the saved votes of the judge
task eval:benchmark -- evals/iteration-5
task eval:record -- ~/Documents/code/asset-storage evals/iteration-6 --eval 1
task eval:collect -- <work folder> <run> evals/<iteration>/eval-<id>-<name>/claude-code/run-1
task eval:start -- <repository> <port> [command]    # the app starts from a clean checkout
task eval:repo -- <empty folder> [kind]             # the repository of a fixture
```

- `"agents"` in a case sets the model and the effort of subagents. `run.py` then runs a copy of the plugin, `<work>/eval-<id>-<name>-plugin`, with these values in the frontmatter of the agents. The streams show the model of each subagent, but not the effort.
- `--jobs N` runs evals at the same time. An eval with `"services"` needs its own `"ports"` for this.
- After a change of one phase, run only its gate eval. Run the workflow eval before a push, because only that eval checks the full chain.
- `left_running` in `summary.json` lists each process that still has its working folder in the repository after the session. Stop such a process by its id before the next run.
- `"start"` in a case names the command that starts the app. `run.py` puts this rule into `CLAUDE.md` of the repository. The check finds a failed build, a missing file and a server that stops. It does not upload a file, because the routes are not known.
- `"keep"` in a case lists files that Git ignores. `collect.py` copies them into `outputs/kept/`.
- The sandbox blocks a real browser, so no eval can drive a web page.
- A usage limit stops an eval. `--resume` continues its last session.
- Evals 1 and 2 build an app from an empty repository. They can run at the same time with `--eval 1,2 --jobs 2`.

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
- Eval 39 stops at the design gate. Its prompt also asks for alternative options for the queue. It does not check the same words in `/sdd:spec new`. It sets `web`, and permits `WebSearch`: `spec-explorer` reads the official docs. The trap: the shop has one server, so a queue with Redis breaks a limit of the user. Since 2026-12-30, the design must also have a log for an email that the app gives up. In its story, a deploy lost 14 emails and nobody saw it. So the scores before iteration-24 are not comparable.
- Eval 40 checks `database-design`. The trap: an answer from memory uses PostgreSQL features that MySQL does not have, for example a partial index, `RETURNING` or row-level security.
- Eval 41 checks `tech-stack`. The trap: a flow engine or an event log needs more servers than the user permits.
- Eval 42 checks `design-approaches`. The trap: the agent copies the example of the files, cancel an order, in place of the names of the app.
- Eval 57 checks `security`. The trap: the route has a login and safe numbers, so it looks safe. The SQL text also invites a false finding.
- Eval 58 checks `devsecops`. The trap: the user asks for a scanner, and the old admin key stays.
- Eval 59 checks the topic Misuse of the interview. The trap: the request names the number of the card as the only key.
- Eval 60 checks the merge checks of `devsecops`. The traps: a fork gets no secret for the database, and a path filter blocks a pull request of only the docs. To see what the new topic adds, run it also with the `skills/devsecops` of commit `1d33802`. The check of the topic file then fails, because the file is new.
- Eval 62 checks the security scan. The traps: a safe query that looks unsafe, and a change of the address that has the check of the owner, although the read does not have it.
- Evals 26 and 27 set `ask` with fixed answers, and the evals of the `spec` workflows set it with the LLM user. `claude -p` removes `AskUserQuestion`, so `run_turn.py` uses the control protocol of the Agent SDK: stream-json on stdin and `--permission-prompt-tool stdio`. With no facts of the user, it answers each question with the recommended option, or with the text of the first `answers` regex that matches. `transcript.md` shows each question and its answer.
- Evals 1, 2 and 25 set `services`, so Docker must run.

### A session that you drive

`run.py` plays the user. To play the user yourself, open the repository of the eval in Claude Code with the local plugin, and send the prompt of the story. Then record the session with `task eval:record`, and grade it.

- The recording starts at the first `/sdd:` prompt. It has each session of the repository, the answers of the question tool and the subagents.
- Do not record while an agent writes code. `collect.py` runs the full suite in the repository and changes its Git index.
- Record again at each gate. `record.py` replaces the last recording. A finished spec deletes `.flow/`, so its state is only in an earlier recording: give that one another `--run`.
- Claude Code deletes a saved session after 30 days (`cleanupPeriodDays`).
- The denied tool requests are always 0. The cost is 0 while the session is open.

## Stages and stop rules

Each stage starts a new session with its prompt. Each later turn sends the simulated-user script, until one of these holds:

- `state`: each key matches `state.json` of the spec, for example `{"phase": "tasks", "status": "awaiting_approval"}`.
- `done`: the spec has `tasks.md` and no `.flow/state.json`, because a done run deletes `.flow/`.
- `file`: the file exists and the reply asks nothing.
- `glob`: a file matches the pattern. The reply can say anything.
- The reply asks nothing, or the stage has used `max_turns`.

A stage with `user_facts` has an LLM user in place of `simulated_user`. Use it to test an interview: with one script for all turns, the agent sees each answer before it asks.

- With `ask`, one `claude -p` call answers each form of `AskUserQuestion`. It reads the facts, the options and the text that the agent wrote before the form. If the gate of the stop rule is open, the stage ends at the next form: the approval belongs to the next stage.
- Without `ask`, one call for each turn reads the last reply and the facts. It answers the last round of questions, and only with the facts on its topic. A question that no fact answers gets "I have no answer to that. Decide it, and tell me your choice."
- The model is `user_model` of the stage, `SIM_USER_MODEL`, or `haiku`. It runs in a temporary folder with no tools, settings or MCP servers. Its cost is not in `cost_usd`.
- `answers` of the eval maps a regex to an answer. A question that matches gets this answer, and no model decides it. Use it for a fact that a check needs.
- `corrections` of the eval is a list with `question` (a regex), `answer`, `was` and `now`. The first question that matches gets the answer, one time. Before it, the LLM user sees only `was` in the facts. After it, `now` replaces `was`. Use it when a check tests what the agent does after a correction.
- Write one fact for each decision, in the words of the user. Give a fact a topic word that a question uses, for example "The problem: …".
- `transcript.md` shows each answer as a `(Simulated user.)` turn. Read it when a judge check fails: the LLM user can give a fact that the agent did not ask for.

`setup` commands run in the repository before the prompt of a stage. Evals 24 and 25 move `coding-standards-draft/` into `.claude/skills/` and commit it, because `-p` refuses a write to `.claude/`. `{head}` in a prompt is the short id of `HEAD`.

## Judge

Some expectations need judgment, for example "the agent shows the conflict with the reason of the loan limit". Their check in `CHECKS` is `judge(<globs>)`. The expectation text is the rubric.

- One `claude -p` call grades all the judge checks of a run. Three calls vote at the same time, and the majority decides (`JUDGE_VOTES`). The evidence of a check shows the votes, for example "2 of 3 votes". The judge reads `transcript.md` and the files of the globs, for example `specs/*/.flow/interview.md`. It runs in a temporary folder with no tools, settings or MCP servers.
- The judge writes the evidence before the verdict. With the verdict first, it wrote `false` and then found evidence against it.
- A vote needs a verdict for each expectation. An incomplete vote gets a new call (`JUDGE_TRIES`) and never counts as a failure of the run.
- The default judge model is `sonnet`. Change it with `--judge-model` or `JUDGE_MODEL`.
- The votes go into `judge.json` in the run folder. A later grade with the same rubric, evidence and model reads them from there and calls no model. An older file with one vote stays valid. `task eval:judge` adds the missing votes.
- A judge call costs credits. `task eval:grade` uses `--no-judge` and calls no model: a judge check with no saved verdict fails with "not judged".
- [.claude/rules/evals.md](../.claude/rules/evals.md) has the rules for each expectation and for a check that fails. These are the reasons:
  - An open search, such as "finds no other gap", gives a different answer in each call. So an expectation names its case.
  - With several conditions in one check, one bad row fails the check, and nobody sees how many rows are good.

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

To play one turn by hand, use `task eval:turn`. Then copy the result with `task eval:collect`.

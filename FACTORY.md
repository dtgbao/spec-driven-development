# From plugin to software factory

Version 1 of the plugin runs on one computer, and a person starts each phase. This document shows how each phase becomes a **task** of a factory. It uses the terms of the `software-factory` skill. Nothing in this document is built.

## Why the phases fit

| Factory rule | What the plugin does now |
|---|---|
| A run never waits for a human | A gate ends the run. It writes the result and frees the lease |
| A runner keeps nothing | Each phase starts with `spec.py next`, which reads only files |
| The orchestrator starts the next run | `state.json` gives the phase and the status. `reports/rN.json` gives the result of each run |
| Loops have a limit | 3 attempts for one task. 1 automatic rework round, only for P0 and P1 findings with proof at level 4 or 5. Then a human |

## Flow

```mermaid
flowchart LR
  T[Ticket with label spec] --> E[explore]
  E -->|questions in the ticket| H1((human))
  H1 -->|answer| E
  E -->|understanding or approaches| H1
  H1 -->|label agreed| W[write artifact]
  W -->|spec PR| H2((human))
  H2 -->|approve, next artifact| W
  H2 -->|plan and mode approved| I[implement wave]
  I -->|next wave| I
  I -->|CHOOSE| H4((human))
  H4 -->|optional steps| I
  I -->|full suite passed| V[verify the running app]
  V -->|a flow fails| I
  V -->|each flow passed| R[review]
  R -->|proven P0 or P1, 1 round| I
  R -->|code PR and review report| H3((human))
  H3 -->|decide fixes| I
  H3 -->|merge| D[done]
```

## Services

| Slot | Candidate for the first factory | Why | Other candidate |
|---|---|---|---|
| Ticket tracker | GitHub Issues | The labels start runs, and the comments hold the interview | Linear |
| Ticket source | A GitHub issue form | It asks for outcome, user and reason, so the interview is shorter | A feedback button, an error tracker |
| Git host | GitHub | The spec and the code are in one PR, with required reviews | GitLab |
| Orchestrator | GitHub Actions | Its concurrency group replaces the lease. No server to operate | Own server with a queue |
| Runner | GitHub Actions hosted runner | A fresh machine for each run | E2B or Daytona, for parallel implementers |
| Observability platform | None at first | The Actions run page and `reports/` are sufficient for few runs | Langfuse, through the OpenTelemetry export of the harness |

Give the runs the identity of a GitHub App. Events from the default `GITHUB_TOKEN` start no new workflow, so the chain would stop with no message. Check this rule and the price of each product again before the build.

The `coding-standards` skill must be in the repository. A runner reads only Git, so a skill in a user folder does not reach it. `/spec-steering` stays a human task, because it asks questions in rounds.

## Tasks

### 1. Interview (step `understand` or `approach` of a phase)

1. **Trigger:** a ticket gets the label `spec`, or a human answers in the ticket.
2. **Work:** up to 3 `spec-explorer` write `.flow/exploration/`. Then the run posts a round of up to 4 independent questions, each with a recommended answer. When no question remains, it posts the understanding, or the 2 or 3 approaches. Reads the ticket tracker and the git host. Writes a comment, and pushes `.specs/<name>/` to the branch `spec/<name>`.
3. **Next:** nothing. The answer of the human triggers the next run.
4. **Human:** answers each question, and sets the label `agreed`.
5. **No double work:** one concurrency group for each ticket. The run stops if `state.json` already has the `understanding` or the `approach`.

### 1b. Diagnose (phase `diagnose`, workflow `bugfix`)

1. **Trigger:** the label `spec` on a ticket with the symptoms.
2. **Work:** the main agent of the run proves the bug and finds the cause. `spec.py diagnosed` is the automated check. The runner needs the tool of the `verify-<app>` skill only if no test and no command shows the bug. Pushes `diagnosis.md` to the spec branch.
3. **Next:** task 2 for a local fix. Task 1 for a critical fix, because the human selects the approach.
4. **Human:** only if there is no proof. The run posts the attempts and asks for access or a log.
5. **No double work:** one concurrency group for each spec. `state.json` has `diagnosis` after the proof.

### 2. Write an artifact (phases `requirements`, `design`, `tasks`, `plan`)

1. **Trigger:** the label `agreed`, an approved review on the spec PR, or a review that requests changes.
2. **Work:** the main agent of the run writes one artifact, and `spec_lint` must pass, also its layout rules. In `plan`, it writes three. Use a strong model. The context of the interview is gone, so `interview.md` must have each answer. Reads and writes the git host: one commit on the spec PR. The gate output becomes a PR comment.
3. **Next:** nothing. The review of the human triggers the next run.
4. **Human:** reads the text of the artifact. The `details` JSON of `tasks.md` is for the scripts. An approved PR review runs `spec.py approve` with the review text as the quote. A request for changes runs `spec.py reject`. At the tasks gate, the review text also names the mode: `single`, `serial` or `parallel`. Then the run calls `spec.py mode`.
5. **No double work:** one concurrency group for each spec. `spec.py next` gives an open gate, not a second version of the artifact.

`analyze` is an option of this task. Its trigger is the PR comment `/analyze`.

### 3. Implement one wave (phase `execute`)

1. **Trigger:** approval of `tasks.md`, or the end of the wave before it. Also a review with proven findings, or a `decide` comment.
2. **Work:** the implementers of the recorded mode. The runner needs each service of the start command, for example Docker for a database. For the `verify-app` task, it also needs the tool of the `verify-<app>` skill. A mobile or desktop app needs a macOS or Windows runner. Keep the evidence as an artifact of the run, because the approval deletes it. `spec.py red`, `green` and `wave-check` are the automated checks. Reads the spec branch, and pushes code to it.
3. **Next:** the orchestrator starts this task for the next wave. After the last wave, it starts `review`.
4. **Human:** at `CHOOSE`, the choice of the optional steps, as a ticket comment. The run then calls `spec.py optional`. Also if a task is `blocked` after 3 attempts, or if the app does not start: the run writes the failure lines in the ticket and ends.
5. **No double work:** one concurrency group for each spec. The wave and the status of each task are in `state.json`.

In parallel mode, a wave can run on many machines, one runner for each task. Two tasks of one wave have no file in common, so their branches merge with no conflict. `state.json` is the exception. The orchestrator must then write it, not the runners.

### 4. Review (phase `review`)

1. **Trigger:** the last wave ended.
2. **Work:** two jobs, one for each axis. Each `spec-reviewer` reads the diff with no memory of the implementation, and writes `reports/review-N-<axis>.json`. `spec.py gate` merges them into `reviews/review-N.md`, which becomes the PR review.
3. **Next:** `implement` once for proven P0 and P1 findings. Else the human decides each finding, and `spec.py decide` opens the tasks of the fixes.
4. **Human:** decides each finding in a PR comment: fix, won't fix or later. After the fixes, the human asks for another review or merges the PR. What the human finds becomes a new lint rule or a new check of the reviewer.
5. **No double work:** the number of the review is in the state. A review of the same commit does not start again.

### 5. Sync

1. **Trigger:** a push changes an approved artifact.
2. **Work:** `spec.py sync` marks the later artifacts as stale and opens the affected tasks again. Reads and writes the git host.
3. **Next:** `write an artifact`, for the first stale artifact.
4. **Human:** approves each changed artifact.
5. **No double work:** the hash of each approved artifact is in the state. The same content gives `IN SYNC`.

### Ticket source: issue form

The form files no ticket twice, because a person submits it one time. If an error tracker files tickets later, use the fingerprint of the error as the key. Search for it before the ticket is made.

## Brakes

| Brake | In the plugin now | In the factory |
|---|---|---|
| Automated checks | `spec_lint` (content and layout), red and green, wave check, full suite | The same commands as required checks |
| Automated review | Two `spec-reviewer` axes, each in a fresh context | The same, as two jobs |
| Human review | Each gate, and a decision for each finding | PR review for the spec and for the code |

## What must change first

1. **Commits.** Version 1 makes none. A runner keeps nothing, so each run must push `.specs/` and the code.
2. **Approval.** `spec.py approve --quote` trusts its caller. The factory must take the approval from the review event and record the person.
3. **The lease.** It is a file on one computer. The concurrency group of the orchestrator must replace it.
4. **The working files.** `.specs/<name>/.flow/` holds the state, the interview and the reports. Git ignores it, and version 1 deletes it at the end of the run. The factory must keep `.flow/` on a work branch or in run storage until the human approves the review.
5. **Logs.** `logs/` and `extracts/` are not in Git. The run makes the extracts again. Keep the logs as run artifacts.

## Checks for a change of the plugin

The plugin is in Git. Each push to `main` that changes `skills/` or `agents/` gets one version bump, as [CLAUDE.md](.claude/CLAUDE.md) says. It has no CI yet. Before the factory:

1. Add one required check: the unit tests, `claude plugin validate --strict .`, and the same version in both plugin manifests. A template change then fails the check if the lint and the good specs stay the same.
2. A real session costs credits. Start it by hand only. Give it a stop point and a cost limit.
3. Keep each eval run in `evals/`, with its cost and the gate where it stopped.

## Order of work

Start with one trigger. Open the next one only when the brakes are reliable.

1. `write an artifact`, started by hand for one ticket each day.
2. `review` on each code PR, also for PRs that people write.
3. `implement`, for `quick` and `bugfix` specs only.
4. `explore` from the ticket label.
5. `sync` on a push.

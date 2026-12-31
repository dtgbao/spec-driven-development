# DESIGN: sdd plugin

This file states the agreed design and the reason for each choice. [GLOSSARY.md](GLOSSARY.md) has the words. [NOTES.md](NOTES.md) has the evidence. [FACTORY.md](FACTORY.md) has the plan after version 1.

**Purpose.** The plugin turns a request into agreed requirements, a design that follows them, and tasks that implement it. Then it proves the result. It works for any project, feature or bugfix, in any language.

### What controls the work

| | Who decides | What it can stop |
|---|---|---|
| Agreement | The user, with a yes to a short statement | The first document |
| Gate | The user, on a finished document or the finished change | The next phase |
| Check | A script | Only a wrong form, a broken link between documents, or a failed proof |
| Guidance | The agent, with judgment | Nothing. It needs no recorded reason |

- The scripts of `spec` name no language, framework or tool. The agent finds these facts and records them ([ADR-0001](docs/adr/0001-keep-language-knowledge-out-of-the-scripts.md)).
- The smallest install is `skills/spec` with its own subagents. Each other skill can be absent. Only the security scan needs `security` (§8).
- A **companion skill** (`spec-setup`, `spec-steering`, `spec-system`, `spec-adr`) makes something that stays in the repository. If it is installed, `spec` must ask the user about it. If not, `spec` recommends it one time and continues.
- An **advisor skill** (`tech-stack`, `design-approaches`, `design-patterns`, `database-design`, `security`, `devsecops`) helps with one choice. `spec` reads it with no question. Its tables are examples of the method, not a limit.
- For a choice that no table has, for example in Go or Rust, `spec-explorer` researches with the same method.
- The plugin is not published, so no rule and no parser is for an old format.

### The change of 2026-12-29

The user agreed on this design on 2026-12-29. The work has four parts, on a branch of its own:

| Part | State | Change |
|---|---|---|
| 1. Templates and phase files | Done | Success Criteria and Out of Scope, every option by popularity, a design approach as the first ADR, the place of the later findings, less form in the working files |
| 2. `spec_lint.py` | Done | 74 rules became 34 (§9), and each finding is an error. `spec.py reason` is gone. The `tests` of a task name its test files. The gate shows what two removed rules checked |
| 3. `spec.py` | Done | No language list, no reader of test output and no old state. `checks.py` is gone. New records: the offers, the time limit, the tools, the skip of the app and a bug with no proof. One gate for a sync |
| 4. The other skills, the agents and the eval fixtures | Done | No support for an old skill form: `steering.py split` and its findings are gone. `spec-adr` records a design approach that the code already has. `spec-e2e` can use a verify skill that a person wrote. `spec.py` plays the documents of the fixture `shop` |

**Form of the working files.** A script checks only what it must read:

| File | Checked | Guidance |
|---|---|---|
| `options.md` | A part for each need | The number of options, the cells of the table, the practices |
| `diagnosis.md` | The bug command fails two times, no debug code stays, one hypothesis is confirmed | The number of hypotheses |
| The review report | The fields that `spec.py` reads, and a reason for each blocker | The length of a text, the number of locations |
| Coding standards of a new project | The skill exists, if the user asked for it | Its own form. `spec-steering` lints it |

### One design, and the system design

The user agreed on this on 2026-12-29 (questions Q47 to Q66). The other sections of this file show the present code.

| Part | State | Change |
|---|---|---|
| 5. One design with no levels | Done | Removed `design-high.md`, `--design-level`, `design_level`, the `LEVEL` line, the lint form `design-high` and their examples. The saved designs of the fixtures `shop-core` and `expenses-upload` have one part for each flow. Architecture gets an optional `### Messages`, and Data Models an optional state diagram |
| 6. Infrastructure in `tech-stack` | Done | `references/infrastructure.md` with four needs, and its registry checks |
| 7. The skill `spec-system` | Done | `SKILL.md`, `templates/system.md` and the good example `tests/system/ticket-sales.md`. No script (§11, System design) |
| 8. `spec` uses a system design | Done | `spec` offers the skill for a request that is too large for one spec. `new --system <path>` puts the document in the output of `next` and in the briefs (`SYSTEM`) |

**Why no levels.** A design always goes from the systems down to the pseudocode of each flow. A design of systems alone leaves the function bodies open, so each implementer must invent them. No eval measured the effect. Kiro has the two levels only as a choice at the start of Design-First. Its page has no step from high to low (NOTES.md §2).

**A system design is another scope, not another level.** One system design leads to several specs, and each spec has its own `design.md`.

```mermaid
flowchart LR
  R[Request for a whole system] --> S[spec-system]
  S -->|user approves| D[docs/system/name.md]
  D --> S1[Spec 1: setup, CI/CD, deployment files,<br/>one thin main flow]
  S1 --> S2[Spec 2: the next part]
  S2 --> S3[Spec 3: ...]
```

| Decision | Reason |
|---|---|
| Use it if the work needs two or more specs, or if hosting, load or cost is open | For one service, the approach question is sufficient |
| `spec-system` is a companion skill. If a request is too large for one spec, `spec` offers it. If it is absent, `spec` recommends a split | `spec` works alone |
| Three steps, then the document: load and limits, the shape of the system, the technologies with their cost. The approval of the document is the only gate | The user selects before the document exists, as in `spec` |
| A slow or unstable system needs a measurement first. A diagnosis of the team is sufficient: the skill asks for its numbers. The user can skip it, and the document then says "not measured" | Without a baseline, nobody can prove that the new design is better |
| No code detail, with two exceptions: the contracts between the parts, and the riskiest mechanism with the test that proves it | The other specs depend on them |
| Each price has the official page, the date and the calculation, for the expected load and the peak | The user can change the load and see the new cost |
| It describes the deployment. A spec writes its files. The user starts each step that creates paid resources or changes production | These steps cost money or touch real users |
| The first spec has one thin main flow. It also has the setup, the CI/CD and the deployment files that do not exist yet | A scaffold alone does not prove that the parts connect |
| Its decisions are firm for each spec of its list. If a spec must break one, the agent stops and asks. After a yes, it changes the document first | One place has each decision |
| No lint | The user reads and approves it. No script reads it |
| After the approval, it offers `spec-adr` one time | The document shows the present state. An ADR keeps the reason and the rejected options |
| Design-First stays. A technical design that the user brings is the first approach, and its decisions are firm limits | It changes only the order of the documents |

**The parts of `docs/system/<name>.md`:** Load and Limits, Overview (the diagram, and the owner of each kind of data), Technologies, Flows (also when a part fails), Riskiest Mechanism, Resources and Cost, Setup, Deployment, Path from Today (only for an existing system), Specs (the list, in order).

**The needs of `infrastructure.md`:** cloud resources as files (Terraform is the default), cloud resources declared in the app code (Encore), CI/CD, and load tests. Encore is an option only if its languages and clouds fit. The row says that the free SDK creates no cloud resource: the paid platform does, or the user provides them. `tests.test_principles` wants a design approach for each platform table, so this table is an exception there.

## 1. Shape

A script owns the state and selects the phase. The main agent and the user own the spec: the agent interviews the user and writes each document. The agent also finds the cause of a bug. Subagents explore, analyze, implement, drive the running app and review.

```mermaid
flowchart LR
  U([User]) <-->|interview, gates| M[Main agent<br/>skill: spec]
  M <-->|next, gate, approve, wave| S[spec.py<br/>owns state.json]
  M -->|brief: paths and IDs| A[Subagents]
  M -->|documents| F
  A -->|findings, code, reports| F[(.specs/name/)]
  S <--> F
  S --> L[spec_lint.py] --> F
```

### Rejected shape

| | Chosen: one skill, state machine in a script | Rejected: one skill for each phase |
|---|---|---|
| Boundary | `spec.py next <name>` returns the phase, the one phase file to read and a brief for each subagent | `spec-requirements`, `spec-design`, `spec-tasks`, … Each skill finds its own state and names the next skill |
| State owner | `spec.py` only | Each skill writes state |
| Ways to continue | One: `/sdd:spec continue <name>` | One for each phase. The user must know the order |
| Always-loaded text | One description for each skill | 4 or more descriptions more |

Reason: the chosen shape has one owner for the state and one way to continue. The caller knows only the spec name.

## 2. Files

```text
spec-driven-development/
├── Taskfile.yml                   # commands of the maintainers. It includes the ones of tests/ and evals/. The plugin does not need it
├── plugin.json                    # Agent Plugins manifest (agent-plugins.org, schema 1.0.0)
├── .claude-plugin/                # Claude Code manifest and its local marketplace
├── .agents/
│   └── plugins/                   # local marketplace of the other harnesses
├── .claude/
│   ├── CLAUDE.md                  # the main commands and format steps. At the root, `claude plugin validate --strict` fails
│   ├── settings.json              # starts the hooks
│   ├── hooks/
│   │   ├── check_python.py        # after an edit: ruff and ty
│   │   └── goal_check.py          # at the end of a turn: asks for the goal check if skills/ or agents/ changed
│   └── rules/
│       ├── evals.md               # rules for an eval and a failed check. It loads when an agent opens a case or a saved run
│       └── spec-goal.md           # goal check. It loads when an agent opens a file of skills/ or agents/
├── agents/                        # 6 agents, Claude Code format. Source for the other formats
├── skills/
│   ├── spec/
│   │   ├── SKILL.md               # router, and the rules to ask the user. Short, because each session reads it
│   │   ├── phases/                # steps of the main agent, one file for each phase
│   │   │   ├── new.md             # before the first phase: the size, the workflow and the request
│   │   │   ├── requirements.md
│   │   │   ├── companions.md
│   │   │   ├── approach.md
│   │   │   ├── project.md
│   │   │   ├── design-approach.md
│   │   │   ├── write.md
│   │   │   ├── options.md
│   │   │   ├── analyze.md
│   │   │   ├── diagnose.md
│   │   │   ├── sync.md
│   │   │   ├── execute.md
│   │   │   ├── review.md
│   │   │   └── scan.md            # the security scan. It is not a phase of a spec
│   │   ├── templates/             # one template for each artifact
│   │   │   ├── requirements.md
│   │   │   ├── bugfix.md
│   │   │   ├── design.md
│   │   │   ├── design-bugfix.md   # changes design.md for a bugfix
│   │   │   ├── design-first.md    # changes design.md for the design-first workflow
│   │   │   ├── user-interface.md  # a part of design.md
│   │   │   ├── tasks.md
│   │   │   ├── diagnosis.md
│   │   │   ├── rules.md           # writing rules
│   │   │   └── smells.md          # code smells for the reviewer
│   │   ├── principles/            # design principles, applied only on a signal
│   │   │   ├── backend.md
│   │   │   ├── modules.md
│   │   │   ├── contracts.md
│   │   │   ├── retries.md
│   │   │   ├── observability.md   # logs, always
│   │   │   ├── metrics.md         # for reference
│   │   │   ├── tracing.md         # for reference
│   │   │   ├── frontend.md
│   │   │   ├── mobile.md
│   │   │   └── desktop.md
│   │   ├── checks/
│   │   │   ├── guide.md           # settings and hooks
│   │   │   └── check_file.py      # hook of the agent, copied to the repository of the user
│   │   └── scripts/
│   │       ├── spec.py
│   │       ├── spec_lint.py
│   │       └── scan.py            # briefs, proofs and report of a security scan
│   ├── spec-setup/
│   │   ├── SKILL.md
│   │   ├── verify.md              # creates verify-<app>
│   │   ├── templates/
│   │   └── scripts/
│   │       ├── spec_setup.py
│   │       └── verify_lint.py
│   ├── spec-steering/
│   │   ├── SKILL.md
│   │   ├── topics.md
│   │   ├── sources.md
│   │   ├── templates/
│   │   └── scripts/
│   │       └── steering.py
│   ├── spec-system/
│   │   ├── SKILL.md
│   │   └── templates/
│   │       └── system.md          # the parts of docs/system/<name>.md
│   ├── spec-adr/
│   │   ├── SKILL.md
│   │   ├── templates/
│   │   │   └── adr.md
│   │   └── scripts/
│   │       └── adr.py             # find, lint
│   ├── tech-stack/
│   │   ├── SKILL.md
│   │   └── references/            # one table of libraries for each platform
│   ├── design-approaches/
│   │   ├── SKILL.md
│   │   └── references/            # one file for each design approach, and an overview.md for each side
│   │       ├── backend/
│   │       └── frontend/
│   │           └── <framework>/
│   ├── design-patterns/
│   │   ├── SKILL.md
│   │   └── patterns/              # one file for each of the 22 GoF patterns
│   ├── database-design/
│   │   ├── SKILL.md
│   │   ├── LICENSE                # for the Postgres copy
│   │   └── references/
│   │       └── <engine>/          # one file for each rule
│   ├── devsecops/
│   │   ├── SKILL.md
│   │   └── references/            # one file for each topic. scanners.md has the table of the tools
│   └── security/
│       ├── SKILL.md
│       ├── LICENSE                # for the rules of codeguard
│       ├── references/            # one checklist for each topic, with the file names of codeguard
│       └── templates/report.md    # the security report
├── tests/                         # unit tests
│   ├── Taskfile.yml               # the tasks `test`
│   ├── specs/                     # good specs
│   ├── standards/                 # a good coding standard
│   ├── verify/                    # a good verify skill
│   ├── adr/                       # good ADRs
│   ├── system/                    # a good system design
│   ├── readme/                    # a good project overview
│   └── sql/                       # tables for the SQL examples
├── evals/                         # run, grade and benchmark scripts
│   ├── Taskfile.yml               # the tasks `eval`
│   ├── cases/
│   │   └── spec/                  # one file for each workflow gate
│   ├── fixtures/
│   └── iteration-<n>/             # runs, not in Git
├── docs/
│   └── adr/                       # decision records
└── GLOSSARY.md                    # words of the domain
```

The scripts are inside the skill folders. Only the skill base folder is known in all four harnesses.

In the repository of the user:

```text
.specs/
├── offers.json                     # answer to each offer, for all specs
├── scans/                          # Git ignores it
│   └── <date>-<scope>/
│       ├── report.md               # the report of a security scan
│       ├── proofs/<area>/          # the test or the script of each finding, and the evidence of the app
│       └── .flow/                  # an open scan only: scan.json, briefs, reports and logs
└── <name>/
    ├── requirements.md             # artifact. In a bugfix: bugfix.md
    ├── design.md                   # artifact
    ├── tasks.md                    # artifact
    ├── reviews/
    │   └── review-<n>.md           # review report. It stays after the run
    └── .flow/                      # an open run only. Git ignores it
        ├── state.json
        ├── request.md
        ├── brief.md
        ├── interview.md            # answers, agreed understanding, approach and parked wishes
        ├── options.md
        ├── diagnosis.md
        ├── exploration/
        │   └── <focus>.md          # one file for each spec-explorer
        ├── briefs/                 # briefs of the explorers and the analyst
        ├── approved/
        │   └── <artifact>.md       # approved version, for the drift check and the sync diff
        ├── reports/
        │   └── <run>.json          # result of each run
        ├── extracts/
        │   └── <task>.md
        ├── logs/
        └── evidence/
            └── task-<id>-run-<n>/  # what spec-e2e saw in the running app
```

The approval of the review gate deletes `.flow/` with its screenshots. Then only the artifacts and the reports stay, as in Kiro.

The later findings go to a place that the team can read, because Git can ignore `.specs/`. See Review.

`sync` on a finished spec builds the state again from the artifacts in `HEAD`. Each task gets the status `done` and the fingerprint of the approved `tasks.md`. The workflow is `bugfix` if `bugfix.md` exists, else `requirements-first`.

## 3. Skills and commands

| Skill | Commands | Invocation |
|---|---|---|
| `spec` | `new <name>`, `continue <name>`, `analyze <name>`, `sync <name>`, `run <name>`, `status`, `scan <codebase or feature>` | Model and user. The model starts `scan` only on an explicit request |
| `spec-setup` | `<harness>`, `verify` | User only |
| `spec-steering` | `new`, `update`, `readme` | User only |
| `spec-system` | `<what to build>`, `<name>` | Model and user |
| `spec-adr` | `<spec name>`, `code [<path or topic>]` | Model and user |
| `tech-stack` | None. The `spec` skill also reads it by its path | Model and user |
| `design-approaches` | None. The `spec` skill also reads it by its path | Model and user |
| `design-patterns` | None. The `spec` skill also reads it by its path | Model and user |
| `database-design` | None. The `spec` skill also reads it by its path | Model and user |
| `security` | None. The `spec` skill and the Standards axis also read it by its path | Model and user |
| `devsecops` | None. The `spec` skill, the Standards axis and `spec-system` also read it by its path | Model and user |

The plugin has the name `sdd`, so the full command is short: `/sdd:spec`. The docs and the output of `spec.py` use the full command, because another plugin can also have a skill named `spec`. The names of the other skills are less common, so the docs use the short form, for example `/spec-adr`.

`spec.py` is the one tool for all state. Each command takes the spec name first.

| Command | Work |
|---|---|
| `new` | Makes `.flow/` with the workflow and the exact request. `--new-project` records that no source code exists. `--system` names the system design that the spec builds a part of |
| `offer` | Prints the companion skills and the missing tools with no answer, or records the answers (§4) |
| `next` | Claims the next phase. Prints the `READ` line and writes the briefs |
| `status` | Prints the phase and status of one spec or of all specs |
| `set` | Sets `test_command`, `start_command`, `time_limit` or `base_commit` |
| `log` | Appends the questions of one round and their exact answers to `interview.md` |
| `agree` | Records the understanding that the user confirmed. No document can start before it |
| `park` | Keeps a technical wish for the design |
| `explore` | Writes one brief for each focus, 3 at most |
| `analyze` | Writes the brief of `spec-analyst`. The phase selects the job |
| `asked` | Records that the request asks for options |
| `research` | Writes the brief for a need that no table answers |
| `approach` | Records the approach and the stack that the user selected, or why only one exists. Then it gives the brief of the document |
| `gate` | Runs the lint. Opens the gate only with no finding. Prints the facts to approve, also the criteria that only the app proves and the new folders outside the selected tree |
| `diagnosed` | Runs the red command of `diagnosis.md` two times, and finds each probe that stays. Then starts the next phase. `--not-reproduced` records the words of a user who continues with only a log |
| `approve` | Records the exact words of the user. Needs the hash that the gate showed |
| `decisions` | Prints the selected shape and the Key Decisions of an approved or finished design, for `spec-adr` |
| `reject` | Records the note, and opens the phase again. At the review gate, each blocker needs its decision first |
| `mode` | Records `parallel`, `serial` or `single` with the exact words |
| `optional` | Records `property`, `e2e`, `both` or `none` at the tasks gate |
| `skip-app` | Records the words of a user who wants no run of the app |
| `extract` | Writes the extract of one task |
| `red` | Runs the verify command and needs a failure |
| `green` | Runs the verify command and needs a pass |
| `verified` | Checks the report and the evidence of `spec-e2e`. A failed case opens the task of its criterion |
| `wave` | Checks the wave that ended, then prints the next wave. Runs the final task |
| `wave-check` | Runs each done verify command again, except one that passed on the same code. Compares the changed files with the declared files |
| `allow` | Records a file that the plan did not declare. The last gate shows it |
| `unblock` | Queues a blocked task again, with an optional note |
| `decide` | Records a decision for each blocker. The other findings go to later work |
| `review` | Starts another full review |
| `sync` | Finds the first changed artifact. Makes each later artifact stale, and opens one gate for all of them |

## 4. Workflows

The agent waits for the user at each gate (◆). After a yes, it starts the next phase in the same turn. `approve` prints `GO ON` for this. In the eval of 2026-12-28, the agent ended its turn after the yes and told the user to type `continue`. A new session is also possible at each gate, because the files hold all that it needs.

| Workflow | Sequence |
|---|---|
| Requirements-First | interview, requirements ◆ approach, design ◆ tasks ◆ execute, review ◆ |
| Design-First | goal, approach, design ◆ requirements ◆ tasks ◆ execute, review ◆ |
| Bugfix | symptoms, diagnose, (approach) bugfix, design, tasks ◆ execute, review ◆ |
| Quick Spec | interview, approach, requirements, design, tasks ◆ execute, review ◆ |

- Quick Spec is for a well-understood change of any size, as in Kiro. The user trusts the output and does not iterate on each document.
- Quick Spec and Bugfix have one gate before the code, because the user must approve the test seams.
- Design-First is for a user who brings a technical design. Its decisions are firm limits, and it is the first approach. Only the order of the documents changes.
- The four workflows are for each kind of repository. "New project" is not a workflow. It is a fact that the agent states, and the user corrects.
- In Quick Spec, the one gate is the only difference. The agent asks about the approach only if a second real approach exists.
- In Design-First, the requirements phase also checks the design against the criteria. The design came first, so no earlier step compares the two. Each defect is a question to the user. The gate of this phase covers both files. The main agent then checks its own design, so the gate recommends `Dig deeper`: `spec-analyst` has a fresh context.
- The workflow of a spec cannot change. Kiro has the same rule.
- One session can go up to the gate of the tasks. That gate recommends a new session for the code. The files are sufficient to continue from each point.

### The questions about the companion skills

| When | Question | A no |
|---|---|---|
| Before `new`, if the request needs two or more specs, or if its hosting, load or cost is open | A system design with `spec-system` first, only the first part as one spec, or the whole request as one spec if it fits one | Not recorded. It is about this request |
| At the start. In a new project, after the stack | Coding standards with `spec-steering`, and a `verify-<app>` skill with `spec-setup verify` | Recorded for the repository. No later spec asks again |
| After the approval of the design | Record the decisions with `spec-adr` | Recorded for this design |

- If `spec-system` is not installed and the request needs two or more specs, `spec` shows how to split it. No script takes part in this, because only the agent can judge the size of a request.
- `spec.py new` names a skill that is not installed one time (`RECOMMEND`), and the work continues.
- `agree` and `approach` stop while an offer has no answer. In a new project, `project` does this.
- After a yes, the interview continues. Only the design waits: the step `companions` prints how to start the other session.
- The same round asks about a missing lint, format or type tool, and about the scans (§8, Static analysis).
- A skill that exists gets no question. The work always uses it, also if a person wrote it by hand.
- A bugfix gets no such question. The exception is a bug that only the running app shows: then the agent asks about `verify-<app>`.

### The two interviews

The requirements and the approach are two different talks. The first one has no technical topic. The second one starts from the agreed requirements.

```mermaid
flowchart LR
  X1["1 to 3 spec-explorer<br/>behavior, history, domain"] --> I1["interview: people, flows,<br/>limits, errors, edges"] --> A1["agree"] --> R[requirements.md]
  R --> X2["1 to 3 spec-explorer<br/>architecture, stack, options"] --> I2["limits that decide"] --> A2["every approach that fits:<br/>the user selects"] --> D[design.md]
  I1 -.->|park: a technical wish| I2
```

| Shape | Result |
|---|---|
| Chosen: the interview belongs to its document, and the document has the only gate | The user approves the text that counts, one time |
| Rejected: an intake phase with its own gate and `intent.md` | The user approved the same content two times. Business and technical questions came in one list |

- **`step`**: `spec.py` holds each phase at `understand` (no `agree` yet), `approach` (no answer yet) or `work`. A spec that waits for a companion skill has `companions` before its design. A new project also has `project` (§8, A new project). A repository with code whose user wants another structure has `restructure` (§8, The design approach). `next` prints the phase file of the step, and the brief comes only with `work`.
- **Explorers**: each one gets one focus and writes one file, so they run at the same time. `explore` refuses `architecture` and `stack` before the requirements exist. An empty repository needs no explorer.
- **Rounds**: a round has at most 4 questions that do not depend on each other. The agent uses the question tool of the harness, for the gates too. The chat is only for a harness with no such tool. The first version asked one question in each message, and an interview took too many turns.
- **Recommendation**: the first option of each question has "(Recommended)" at the end of its label. In the eval of 2026-12-28, the agent wrote the word only in the description, because the rule did not say which part. The eval checks the label.
- **What the agent asks**: it asks only about the topics that the change touches, and it names the topics that it leaves out. It asks no question that the code answers, such as the error for an unknown id. For each decision of the history that the request conflicts with, it shows the decision and its reason, and asks which one applies.
- **Agree**: the agent restates six fields: outcome, user, why now, success criteria, constraint and out of scope. A field never holds an assumption. A choice that the user gave to the agent, or a rule that comes from the code, is a line below the fields. The next session reads only the files, so a rule with no line is asked again (old eval 58, old iteration-41). `spec.py agree` needs each field and the exact words of the user. "Sounds good" causes one more question.
- **Parked wishes**: "use Postgres" is not a requirement. `park` keeps it, `next` shows it before the approach, and `approach --none` is refused while one exists.

These lines come from a file of an explorer, or from `diagnosis.md`:

| Line | Use |
|---|---|
| `**Test command:**` | One command for each suite, or `none` for a repository with no suite yet |
| `**Start:**` | A command that starts a service, for example a database in Docker |
| `**Tools:**` | The commands that check lint, format and types in this repository, in any language |
| `**Missing:**` | Each gap, for example `Go lint`. The user gets one offer for it |
| `**Standards:**` | The `coding-standards` references that the change touches. `spec.py` puts them on a `STANDARDS` line of each brief and in each extract |
| `**ADRs:**` | The Accepted ADRs that the request touches. `spec.py` puts them on an `ADRS` line of the briefs for the documents |

`spec.py` finds the ADRs with `adr.py find` and lists each one in the brief of the explorer: path, status and title. So the explorer opens only the records that matter, in any folder and format. A repository with ADRs needs the `**ADRs:**` line before the first design, else the gate stops. The first document gate runs the test commands. The user then sees a suite that fails before any change.

### Diagnose

A bugfix starts with the symptoms: the wrong result, the correct result and the place. The agent asks only for what the request does not give. Then it proves the bug before an artifact exists. `bugfix.md` needs the exact steps, and a design for the wrong cause wastes each later phase. The principles come from the `diagnosing-bugs` skill of mattpocock/skills.

```mermaid
flowchart LR
  T["1. failing test"] -->|no symptom| C["2. failing command"] -->|no symptom| A["3. spec-e2e<br/>drives the app"] -->|no symptom| U([4. ask the user])
  T & C & A -->|symptom| M[make it small] --> H["ranked hypotheses,<br/>one probe each"] --> D{spec.py diagnosed}
  D -->|local fix| B[three documents, one gate]
  D -->|critical fix| P["every approach that fits:<br/>the user selects"] --> B
```

- The steps go from the cheapest proof to the most expensive one. The first proof that shows the symptom ends the search. So a bug that a test shows never starts the app.
- `spec-e2e` is too slow to repeat for each probe. Its evidence shows which step the test missed, so the main agent can then write a cheap command.
- A repository with no tests starts at step 2, because a test framework is a decision of the user.
- With no proof, the run stops. It names no cause and offers no fix, because a guess that sounds right gets a design. One exception: the user tells the agent in their own words to continue, and gives a log or a recording. The gate and the report then say "not reproduced".
- `diagnosed` runs the red command two times. Each run must fail, and the output must have the text of the symptom. So a typing error or a flaky test is not a proof.
- `next` keeps the hash of each file. `diagnosed` refuses each other file that changed, so no probe stays. The base is the working tree of the user, not the last commit. So the agent removes a probe by hand: `git restore` deletes the work of the user.
- The red test moves to `.flow/repro/`. The implementer starts from it, and the tree stays clean until the execute phase.
- The phase has no gate. The gate of the plan shows the `CAUSE` line.
- A fix is critical if it changes a public interface, stored data, the owner of a state, a dependency, or more than one module. The user then selects the approach. For a local fix, `approach --none` records the reason, and the user gets no question.
- The main agent makes the diagnosis. It heard the symptoms, it can ask at once, and it writes the fix design from what it saw. A subagent `spec-diagnoser` did this before: each open question cost a restart, and the main agent then read the result again. The cost is a larger main context, so long output goes to a file.
- No explorer runs. The main agent reads the code for the proof, so it also finds the test command, the standards and the ADRs.
- `spec-e2e` stays a subagent: screenshots and page trees are large. It needs a `verify-<app>` skill. With no such skill, the agent asks: create it with `/spec-setup verify`, or give a log or a recording.
- `diagnosis.md` is a working file, so `spec.py` checks its form, not the lint. `design.md` keeps the cause and the causes that are false.
- A sync keeps the diagnosis. After the fix, no command can fail again.
- The agent shows the ranked hypotheses to the user before the first probe and does not wait. The user can know which one is false.

### Dig deeper

`spec-analyst` runs only when the user asks: `/sdd:spec analyze <name>`, or `Dig deeper` at a question or a gate. The phase selects the job.

| Job | When | Output |
|---|---|---|
| `requirements` | Before the approach | `analysis.json`: conflicts, ambiguity, gaps, drift from the understanding and false statements about the code. Each one has possible answers |
| `approaches` | At the approach and the design | `approaches.json`: the ways to build the change, with the cost of each |

- The main agent suggests the approaches itself. The analyst has a fresh context, so it can find a way that the talk left out.
- The reports are JSON, because Claude Code refuses a Markdown report from a subagent. The main agent asks about the findings in rounds.
- It also accepts `bugfix.md`. The analysis of Kiro does not (NOTES.md §2).

### Record the decisions

When the user approves the final design, `approve` prints the selected shape and each Key Decision as `DECISION` lines. An `ADR` line then tells the main agent to ask one question: record them in `docs/adr/`?

```mermaid
flowchart LR
  A["approve: the design is final"] --> Q{record the decisions?}
  Q -->|yes| S["spec-adr writes docs/adr/NNNN-title.md"] --> N[next phase]
  Q -->|no| N
  U["/spec-adr name"] --> S
  C["/spec-adr code"] --> S
```

- The selected design approach is the first item of the question, and the recommended one. The next spec reads that ADR first, so it follows the same structure.
- A repository with code and no such ADR gets one offer to record its design approach.
- The question comes after the approval, not in the gate. Only an approved decision is a record.
- In design-first, the question comes after the requirements phase, because that phase can still change the design. In a quick spec, it comes after the one gate.
- `state.json` keeps the hash of the design that the question was about. A changed design gets the question again.
- The records are written before the first wave. The wave check therefore does not report them as undeclared files.
- The main agent writes the ADRs, because it has the answers of the user. A subagent would ask again for each reason.
- `spec.py` reads the state and the design for `spec-adr`. So one script knows when a design is approved.

### Sync after an edit

`state.json` holds a hash of each approved artifact and of its inputs. An edit makes the later artifacts stale, and `next` returns `sync`.

1. `spec.py sync` finds the first changed artifact and makes each later artifact stale.
2. The brief gives the diff against `approved/`. The main agent changes only those parts.
3. One gate covers all the changed documents. It shows a diff of what changed in each one, so no old part goes through unseen.
4. A completed task stays done if its criteria did not change. An open task keeps its note to correct.
5. The next review is a new round. The reports and the fixes from before the sync do not count, because the code changes.

Each gate command refuses a changed plan file: `gate`, `approve`, `decide` and `review`. Else a run could finish with a plan that no one approved.

### Execute

The tasks gate shows three modes. If the approval names no mode, the main agent asks for the mode alone. If the user does not choose, the mode is parallel. The same gate asks about the optional tests: property tests, end-to-end tests, both or none. So the execution stops only for a task that failed three times, or for an app that does not start.

| Mode | Implementers | Cost (shop spec) | Time (shop spec) |
|---|---|---|---|
| `single` | One for all required tasks. The wave check runs once at the end | 66 | 485 s |
| `serial` | One for each batch of up to 5 tasks in wave order | 76 | 639 s |
| `parallel` | One for each task of a wave | 100 | 468 s |

Each tool call sends the full context again, so one long agent can cost more than many short ones. The batch limit of 5 keeps each context small. An e2e, final or verify-app task ends a batch.

For each wave:

1. `spec.py extract` writes the criteria, design parts, test cases, files, verify command and standards of one task. It leaves out the optional steps that the user did not select. After a rejection or a review fix, it also holds the note to correct.
2. In parallel mode, one `spec-implementer` runs for each task. Two tasks in one wave share no file.
3. `spec.py red` runs the verify command and needs a failure. `green` runs it again and needs a pass. The proof is the exit code, because the output of a test runner is different in each language. The script runs the command, so an agent cannot only claim a result.
4. In a bugfix, the extract names the red test of the diagnosis, and not `diagnosis.md`, which has the cause. The fix part of the design is in a separate file that `red` names. The implementer writes the reproduction test before it sees the fix.
5. `wave` runs `wave-check` on the wave that ended. A command does not run again if it already passed on exactly the same code. A failed command gives `REGRESSION` for the task that owns the command. `SUSPECT` lines name the likely cause. First choice: a task of this wave whose changed file is in the log. Else each task of the wave that changed a file. The main agent restarts the suspects, not the victim. A restart of the victim cannot repair a fault of another task.
6. A task that fails three times stops the run with status `blocked`.
7. Each command has a time limit. The spec records it, and the default is 15 minutes. A timeout is not an attempt.

**What an exit code does not show.** A run with skipped tests, or with no test, can have exit code 0. So three other steps cover it:

- The red step fails if the test does not run, because it needs a failure first.
- The implementer reports how many tests ran and how many were skipped.
- The reviewer gets each test file that changed after its red result. A new skip is a finding.

A chain saves subagents. It has up to 3 tasks in the next waves, and each task changes files of the task before it.

- `wave` prints one `CHAIN` line and the first extract only.
- `green` prints the next extract only after a pass. So the agent cannot write the code of a later task.
- `green` refuses a change to a file of another task of the chain.
- A chain member must not share a top folder with the other tasks of these waves.
- A stopped chain starts again at its first open task.

Then only the e2e, final and verify-app tasks remain. The user selected the optional steps at the tasks gate, and `spec.py optional` has the exact words. Property steps run as a second pass of their tasks, with no `red`, because the code exists. `spec-implementer` writes the tests of the e2e task.

### Verify the running app

A test proves a part. It does not prove that a user can do the flow in the real app. If the repository has a `verify-<app>` skill, the last task drives the app after the full suite. This is required in each workflow. A run that passed is a proof, as a green test is.

```mermaid
flowchart LR
  F["final: full suite"] --> V["verify-app: spec-e2e<br/>launch, drive, evidence, clean up"] --> C{spec.py verified}
  C -->|pass| R[review]
  C -->|fail| T["the task of the criterion opens:<br/>one spec-implementer"] --> F
  C -->|"blocked, or the third fail"| U([user])
```

- `spec.py` finds each skill with the name `verify-<app>`, also one that a person wrote by hand. `spec` reads its `SKILL.md` and does not check its form. It looks again one time before the review, because a skill can come later.
- Each app that the change can affect gets at least one flow. The design gate names each other app, with the reason.
- Only the user can skip this step, in their own words. The agent never offers it. The report then says "not verified in the app".
- The task has no command and no exit code. So `spec.py verified` checks a report: one result for each V case, and evidence files with content. Each run gets its own empty evidence folder, so old evidence proves nothing.
- A failed case opens the last behavior task that covers its criterion. The note has the expected result and what the agent saw. The full suite and the app then run again.
- After the third failure, that task is `blocked`. The note of the user goes to the implementer together with the failure.
- An app, a tool or a login that does not work is `blocked` at once. Only the user can repair it.
- `spec-e2e` runs `verified`. If it stops before that, `wave` records the report that it left. In old iteration-37 the agent did not record a failed case, and the main agent did the rework outside the workflow.
- `verified` refuses a run that changed files of the repository. The next wave takes a new snapshot, so its check would not find them.
- Each review fix also opens the final task and the verify-app task.
- The evidence is in `.flow/evidence/`. The review report gives its paths, and the approval deletes it.

The plugin makes no commit. The last gate prints the files to commit.

## 5. Review

After the last wave, two `spec-reviewer` agents review the diff since `BASE`. They run in parallel, each with a fresh context. A change can pass one axis and fail the other.

```mermaid
flowchart TD
  N["full review: two briefs"] --> S[spec-reviewer, Spec axis] & T[spec-reviewer, Standards axis]
  S & T --> G{gate}
  G -->|proven blocker, once| X[execute: one implementer]
  G -->|blocker| U([user decides each blocker])
  G -->|no blocker| R([ready to merge: finish?])
  U -->|"fix, or one general rule"| X
  X --> K["check: Spec axis, changed lines, blockers only"] --> G
  U -->|"won't fix, later"| R
  R -->|approve| D[done]
  R -->|review| N
```

**The quality bar.** The change is ready to merge when no blocker is open. The field `blocker` gives the reason:

| Reason | Meaning |
|---|---|
| `flow` | A main flow, a typical input or a measured result of `### Success Criteria` fails |
| `data` | In normal use, a user loses data or sees the data of another user |
| `security` | A person can do or read what the spec does not permit |
| `build` | The app does not build or start, or a test fails |

| Finding | Result |
|---|---|
| One of the four reasons, also for an item in Out of Scope | Blocker |
| An item in `## Out of Scope` that is not there | No finding |
| A result that nobody can measure yet, for example a use after one month | Later |
| A problem from before the change, and each other finding | Later |

**Later findings.** At the finish, `spec` asks where they go. Git can ignore `.specs/`, so they need a place that the team can read:

| Place | Form |
|---|---|
| The issue tracker | One issue for each finding that the user selects. No issue without a yes |
| `docs/issue-<number>/findings.md` | For a request that comes from an issue |
| `docs/<feature-name>/findings.md` | For each other request |
| Nowhere | The review report still has them |

- `spec` warns the user before a security finding goes to a public place.
- `tasks.md` keeps no copy. The next spec reads these files or the tracker.
- Why: in iteration-6, reviews 3, 5, 8 and 9 had 7 High findings, all for a rare form of a picture. The old rule gave P1 to each proved miss of a requirement, so the reviews did not end.
- One full review runs, then one `check` after the fix of a blocker. `DIFF` of the check compares two Git trees, so it shows only the lines of the fix. `spec.py` writes the trees with an own index, and makes no commit.
- After the check, the fix of a blocker ends the review with no third one. Another review runs only if the user asks.
- `same_as` marks a blocker with the cause of an earlier one. `decide` then refuses `--fix`, and `--rule` records one general rule for the implementer.
- `KNOWN` lines give the later and the refused findings to the next reviewers, so that they do not come back.
- `approve` also ends a check, or a review that the user asked for, before its report exists. The first review cannot be left out.
- A plan change during the review starts a full review.

| Axis | Reads | Looks for |
|---|---|---|
| Spec | `interview.md`, requirements or bugfix, design, tasks | Missed or partial criteria, wrong behavior for an input that no test has, tests that prove nothing or do not give the input of the criterion, a new skipped test, broken readers in Blast Radius, scope creep |
| Standards | `coding-standards` skill, `AGENTS.md`, `CLAUDE.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`, the Key conventions of `README.md`, other docs, `security` and `devsecops` if they are installed, `templates/smells.md` | Breaks of a documented rule or a stated rule. A weakness that the change adds, with a proof. Code smells as judgement calls, P3 or P4 only. A documented rule overrides a smell |

- `spec.py` checks that `BASE` resolves and that the diff is not empty before it writes the briefs. `spec.py set <name> base_commit <ref>` changes the fixed point and writes the briefs again.
- Each finding has a severity P0 to P4 and a proof level 1 to 5.
- Each reviewer writes JSON. `spec.py` numbers the findings, writes `reviews/review-<n>.md` with the proofs, the notes of each axis, the run of the app and the differences from the plan.
- The description of a finding is a list of decisive locations, usually 1 to 4, `<path>:<line>` or `<path>:<start>-<end>`, each with a note. A note and the impact are short, about 20 words. Each hunk of the fix has a line `// <path>:<start>-<end>`. A fix that changes no line is a `$ <command>`: 6 of 14 findings of iterations 32 to 38 had such a fix. `gate` checks this form and stops with `FORM` lines for the reviewer.
- The title is `## Report: <spec name>`, because the plugin makes no commit and no PR.
- The chat gets no part of the report. The gate prints a `SAY` line: the verdict, the number of findings for each severity, and a Markdown link to the file. The agent copies it, and asks about each blocker by its ID and title.
- When a second report follows, the `SAY` line says so before the fix starts.
- Each gate of a document prints a `LINK` line in the same form, for example `[design.md](.specs/<name>/design.md)`.
- Two findings of different axes merge when they name the same file and their line ranges overlap. The more severe one leads, and an `Also found by` line names the other axis. Each reviewer has its own context, so both can find one bug.
- In one severity, the Spec findings come first.
- The verdict has two values: Ready to merge, or Not ready to merge with the number of blockers.
- Automatic rework runs once, and only for blockers with proof at level 4 or 5. After that, the user decides. A fix that changes the requirements or the design needs a yes first.
- `decide` needs one decision for each blocker. A fix becomes the step `Fix [R<n> <ID>] <title>` of the task that declares the file. Each file of the fix diff becomes an allowed file of that task, so that the implementer does not copy a helper to stay in its files. A later item goes to the place that the user selects at the finish.
- The lint reads `P4` in `[R1 P4-2]` as a finding, not as design property P4. It must pass on the new `tasks.md` before `decide` writes the report. The decision approves the new `tasks.md`.
- One implementer fixes all the open tasks. Then the final task runs the full suite.
- A review after the first one gets `PREVIOUS`, `CHANGED` and `KNOWN`, and marks each new finding.

## 6. Subagents

| Agent | Work | Writes | Default model, effort |
|---|---|---|---|
| `spec-explorer` | One focus: behavior, history, domain, architecture or stack. Also the options for a need that no table covers | `exploration/<focus>.md`, `options.md` | haiku, high |
| `spec-analyst` | A deeper check of the requirements, or other approaches. Only when the user asks | `analysis.json`, `approaches.json` | opus, medium |
| `spec-implementer` | One task, one chain or one batch, test first. Also the end-to-end tests of the e2e task | code, tests | sonnet, medium |
| `spec-e2e` | The verify-app task: it drives the running app. Also reproduces a bug that no test and no command shows. It writes no test | evidence, `report.json`, feature files of the skill | haiku, high |
| `spec-reviewer` | One review axis, with proof | `reports/review-N-<axis>.json` | opus, medium |
| `spec-scanner` | One area of a security scan, with a proof for each finding | `reports/<area>.json`, proof files | sonnet, medium |

`spec.py` (`scan.py` for a scan) writes the prompt of each subagent to a file and prints its path. The main agent passes the `BRIEF`, `TASK` or `CHAIN` line, and adds only the text that the phase file gives. The main agent uses the agent name exactly as its list shows it. In Claude Code, a plugin agent has the prefix `spec-driven-development:`, and a call without it fails.

`spec-e2e` has no `tools` list. In Claude Code, such a list hides each MCP tool, and the simulator control of the harness is one. It decides if a result is correct, and a light model can report a false pass. So it has high effort, and `spec.py verified` checks its evidence files. No eval has compared the models.

### Who writes the documents

The main agent writes them. Version 0.11 and before had a subagent `spec-author` for this work.

| | Chosen: the main agent writes | Rejected: `spec-author` writes |
|---|---|---|
| Understanding | The agent that heard the user writes | The author knows only the files. It returned open decisions, and each one cost a restart |
| Quality (old eval 17, 3 runs) | 59 of 60 on Opus, 51 of 60 on Sonnet | 57 of 60 with a fixed Opus |
| Cost of `requirements.md` | $0.76 on Opus, $0.26 on Sonnet | $0.60 |
| Context | The documents stay in the main context | Only a report stays |

- The user made this choice: the user and the main agent own the spec.
- The cost is a rule for the user: the model of the session decides the quality of the spec. The README and `spec-setup` recommend Opus.
- `git show 0fe7b3b:evals/README.md` has the measurements (old evals 17 and 39).
- The writer runs the code for each fact that the understanding or a file of an explorer states. It asks the user about each difference.
- It asks before it writes. An open decision becomes a round of questions, not a note in the document. The answer goes into `interview.md`, and the last answer wins.

Each agent returns this report and nothing else. The gate already shows the details, so prose in the report only costs context.

```
STATUS: done | blocked | failed
PATHS: <files>
COUNTS: errors=0 tests=14 skipped=0
OPEN: <decisions for the user, or none>
```

## 7. State file

`spec.py` is the only writer.

```json
{
  "schema": 3, "name": "book-holds", "workflow": "requirements-first",
  "base_commit": "3f2a…", "test_commands": ["cd backend && pytest", "cd frontend && npx vitest run"],
  "start_command": "docker compose up -d --wait db",
  "phase": "design", "status": "awaiting_approval",
  "lease": {"run": "r7", "expires": "2026-12-14T10:30:00Z"},
  "understanding": {"at": "…", "quote": "yes, write it"}, "approach": {"at": "…", "answer": "A: job queue"}, "parked": ["use Postgres"],
  "artifacts": {
    "design": {"sha256": "…", "inputs": {"requirements": "…"}, "approved": {"at": "…", "quote": "yes, approved"}}
  },
  "optional": null, "mode": "parallel", "time_limit": 15,
  "tools": {"lint": ["make lint"]}, "missing": ["Python types"], "offers": {"Python types": "ty"}, "wait": [],
  "tasks": {"1": {"status": "done", "attempts": 1, "red": {"exit": 1, "log": "…"}, "green": {"exit": 0, "log": "…"}}},
  "runs": [{"id": "r7", "phase": "design", "result": "reports/r7.json"}]
}
```

- `status`: `running`, `awaiting_approval`, `blocked`, `done`.
- `test_commands`: one command for each suite. An empty list means that the repository has no suite yet.
- `start_command`: from `**Start:**` in a file of an explorer or in `diagnosis.md`, or from `start` of the setup task after it passes. `spec.py` runs it before the baseline, `red`, `green` and the wave check. A failure stops the run, and the attempt does not count.
- `diagnosis`: in a bugfix, the cause, the red command with its exit code and log (or the evidence of the app), and the paths of the red tests. With no proof, it has `not_reproduced` (the words of the user) and `log`.
- `lease`: stops two runs on the same spec.
- `understanding`, `approach`: the confirmation of the user, and the selected approach. `null` stops the brief of the document. A finished spec that a sync opened has no key.
- `system`: only with `--system`. The path of the system design, for example `docs/system/ticket-sales.md`. The `SYSTEM` line has it: in the output of `next`, and in the briefs of the explorers, the analyst, the documents and the review. The brief of the tasks does not have it, because the design already obeys it.
- `project`: only in a new project. `null` until the round, then `{"approaches": {"server": "Layered"}, "folders": ["server", "web"], "tree": ["server", "server/app"], "verify": ".claude/skills/verify-app", "tool": "agent-browser"}`.
- `restructure`: only in a repository with code whose user wants another structure. `{"request": "…"}` until the answer. Then it also has `approaches`, `folders`, `tree` and `move` (`all`, `modules` or `none`).
- `tools`, `missing`: what an explorer or the diagnosis found. `null` in `tools` means that nobody looked, and the first gate says so.
- `offers`: what the user accepted in this spec. `wait` has each companion skill that the design waits for. A no goes to `.specs/offers.json`, because it holds for the repository.
- `time_limit`: the minutes of each command. `app_skipped`: the words of a user who wants no run of the app.
- `sync`: only while a sync is open. `{"kinds": ["design", "tasks"], "resume": "execute"}` has the documents of its gate and the phase after it.
- `passed`: `{"code": "<hash>", "commands": ["…"]}`. The verify commands that passed on the code with this hash. The hash covers each file that Git does not ignore, except `.specs/`. A change of the code removes the list. So the final task runs the full suite one time on the finished code, not two times.
- `checks`: `{"want": ["lint", "types"], "add": ["Python lint=Ruff"]}`. `want` has the kinds that need a command in the final task. `first` has the old files with a finding, from the first wave.
- `schema`: the version of this file. `spec.py` refuses another version. It does not convert an old state.
- `mode`: `parallel`, `serial` or `single`, with the exact words in `mode_choice`. A missing value means `parallel`.
- `optional`: the choice at the tasks gate, `{"property": true, "e2e": false, "quote": "…"}`.
- `verify_skills`: the `verify-<app>` skills. `spec.py` looks for them at the design and again before the review. A verify-app task has its evidence folder in `evidence`.
- The checkboxes in `tasks.md` are a view. `spec.py` writes them, and the artifact hash ignores them.

## 8. Spec format

The templates in `skills/spec/templates/` are the source of truth. This section is a summary. [CLAUDE.md](.claude/CLAUDE.md) lists the steps for a change of the format.

The layout copies the newest Kiro specs, because their outline is shallow and easy to read. Additions of the plugin are `###` parts below the Kiro `##` parts.

- **Style**: brief text. The Introduction has two or three sentences with the agreed understanding. Extra headings are optional. `rules.md` gives the limits of length, from the maximums of seven Kiro specs. They are guidance.
- **Layout**: an empty line after each heading. `---` between requirements and between the `##` parts of the design. A part starts with one sentence, then a table, code or a diagram.
- **Requirements**: criteria are a numbered list (`1.`, `2.`), with `---` between two requirements. Other files cite item 1 of Requirement 2 as `2.1`. `bugfix.md` keeps `1.1`, because its headings have no number. A boundary gets a criterion for before, on and after. A refusal is its own requirement, and it states what stays unchanged. An existing rule that stays and that the change can touch, such as a limit, gets a criterion. If two refusals can apply at the same time, a criterion says which one comes first.
- **Success Criteria**: a part of the Introduction with the main flows, the inputs that people really use and the result to measure. It is the quality bar of the review (§5). Each flow has a V case, and each typical input is the input of a test case.
- **Out of Scope**: a section with what the user decided not to build. The reviewer reads it to decide between fix now and later.
- **Nothing technical**: `requirements.md` names no class, function, table, route, setting or source file. The design has these names. A name that the users type, such as a public function of a library, stays. A goal for the code is a constraint, and its criterion gives a result that a test can see. This is guidance.
- **Design**: the Kiro parts stay at the `##` level, with one exception: one part for each flow replaces Components and Interfaces, Error Handling and Testing Strategy. Architecture gets `### Flows`, an optional `### Project Files` (with a table of the jobs, if a CI/CD workflow changes), and `### Alternatives Considered` (two shapes with signatures, and the reason). Architecture is always there. With no Data Models, the gate says "no data changes". One flow at least gets `### Blast Radius` (`**Safety fact:**`, `**Proof:**`, a risk table with `file:line`). In a bugfix, it is in Testing Strategy. See Flows below.
- **Design principles**: `next` puts a `PRINCIPLES` line with the `skills/` folder in the brief of the phases `design` and `plan`. See Design principles below.
- **Code first**: a design is signatures, types, pseudocode, trees and `diff` blocks. Prose is for what code cannot show. In old iteration-53, the process parts of old evals 77 and 79 had 73 to 160 words and no code. The Kiro low-level design of the same app had 260 words and 352 lines of code in its component, data, process and screen parts. See Code first below.
- **Implementation**: the heading of a function is its signature, or the method and path of a route. Then its pseudocode, if it has branches or an order of work.
- **Messages**: an optional table in Architecture, if two or more processes or outside systems talk to each other. It says what occurs after the last attempt. A state diagram in Data Models is also optional. A process has its own trigger, so it is a flow.
- **User Interface**: a part of each flow that a user sees or operates. See User Interface below.
- **Seams**: a seam has a size. In a flow, the line above the cases names it: "through `Library` (small):". Testing Strategy has a list, `S1` (small), with what it catches and misses. Small has no I/O, medium uses localhost, large uses a browser or an external service. A large seam names its framework.
- **Limit on attempts**: one test case gives one failure more than the limit, and its result shows what is left or the number of calls. The last error alone also comes from code with fewer attempts.
- **Untouched systems**: a failure that must not go to another system gets a criterion, and its test case checks that system too. A constraint alone has no test. This rule needs judgment, so the author and the Spec reviewer apply it, not the lint.
- **Inputs of a criterion**: the interface takes each input that a criterion names, and the test case gives it. To remove such an input is a decision of the user, because the criterion can then never fail. The requirements then change first, with a sync. This rule needs judgment, so the author and the Spec reviewer apply it, not the lint.
- **Test groups**: Unit Tests, Integration Tests, Edge Cases, User Interface Tests (cases through a rendered component) and, for a user flow, End-to-End Tests. They are `####` parts of `### Test Cases` of the flow. In Testing Strategy, they are `###` parts. The line above a list names the seam. One case is `- **TC-1**: <scenario> → <expected> (1.1)`. Cases at a large seam go only in End-to-End Tests.
- **Correctness Properties**: optional. Kiro demands them, so its agent invented a property to clear the warning.
- **Design forms**: `design.md` was 6,500 tokens, the largest rule file. The forms for a bugfix and for design-first are in files of their own, and the `TEMPLATE` line of the brief names only those that apply. The example document and its rules stay together, because each design needs both.
- **No levels**: each design goes from the systems down to the pseudocode. A document of systems only is a system design, not a spec.
- **Design check**: `templates/requirements.md` has a table of defects for design-first, for example a message with no receiver or a retry whose input is gone. Two reference designs had such defects, and no step found them. This check needs judgment, so the main agent does it, not the lint.
- **Bugfix design**: only Overview, Bug Details, Root Cause, Fix Implementation, Testing Strategy and Correctness Properties. It has no flows, because Fix Implementation already has the code. It needs Architecture or Data Models only if the fix changes them.
- **Parts that a form does not have**: the rules of `design.md` name the parts of a flow. `design-bugfix.md` says where that content goes in its form.

### Flows

A design goes from high to low: the systems, the flows, the shared data, then one part for each flow with all that it needs.

```text
## Architecture          ### Design Approach, diagram, ### Flows (flow, trigger, data in, data out), ### Alternatives Considered
## Data Models           optional: a changed schema, or a type of two or more flows
## Renew a loan          one part for each row of Flows, with the same name
   ### User Interface    optional: the screen, its components, what the user sees
   ### Files             the file tree of this flow
   ### Call Tree         the run, from the trigger to each save and outside call
   ### Implementation    one #### part for each function, with its pseudocode
   ### Test Cases        the cases of this flow, in #### groups, with their seams
   ### Blast Radius      optional: what can break, the safety fact and its proof
## Correctness Properties
```

| Shape | Result |
|---|---|
| Chosen: one part for each flow | The reader follows one flow from top to bottom. A task names the flow and gets its context |
| Rejected: the old form, one part for each interface | One flow was split over Architecture, Components, Error Handling and Testing Strategy. The old rule left out the call tree of a new flow |
| Rejected: one part for each level (all files, all call trees, all code) | One flow is still split over four places |
| Rejected: flows, then parts for the interface, the errors and the tests | The first version. The user had to join four parts to see one full-stack flow |
| Rejected: one annotated tree with files, rules and errors | The lines are wide, and a simple function gets no pseudocode |

- **Names**: the user refused "Flow F1:" in the headings. So a `##` part is a flow if its name is a row of Flows. A name has no number.
- **Criterion**: the suffix of a comment, as in a test case: `# no day is lost (1.1)`. It is on the line that decides the criterion. In the second eval of 2026-12-28, 33 of 70 criteria were in no comment of an Implementation. The author now goes through the criteria one time after writing. In design-first, the requirements phase adds the suffixes, because no criterion exists before it.
- **Width**: a line of a tree or of code has no limit. An earlier version had 58 characters, for a narrow pane. The user removed it on 2026-12-28, because it was too strict: it moved comments away from their files.
- **File trees**: each folder has its own line, with its files below it. Each comment is on the line of its file. In the eval of 2026-12-28, the agent corrected the old width with a script. The script put each comment above its file, and a list of paths replaced the tree. The steps of a script go in a `bash` block, which is no tree. Each step has an empty line before its comment. In the second eval of 2026-12-28, 76 entries of the trees were paths, such as `models/asset.py`. The rule now says that an entry is one name, and `user-interface.md` has a deep example.
- **Call trees**: a tree has no comments, because the user found the business logic hard to read between them (2026-12-28). A file tree keeps its comments, because each one is a short label. The rules and the criteria are comments in the pseudocode. A table `Step`, `Rule`, `Criteria` below the tree was tried on the same day. The user rejected it: the pseudocode already has the rules.
- **Shared code**: the first flow has the code of a function. The call in a later call tree ends with `→ Renew a loan`. The code of a function is there one time.
- **Two processes**: one code block for each, with a bold label above it. `→ Server` in the block of the app is a link to the label `**Server:**`. A comment line as the name of a process was not easy to see.
- **Shared files**: a file is in the tree of each flow that changes it. `### Project Files` has only the files of no flow, such as lint settings.
- **Errors** are in the flow that raises them: the type and message in the pseudocode, the status in the table of the route, the text and form in User Interface. A part of its own said each error two times.
- **Data Models** comes before the first flow, because each flow reads it. A type of one flow is in its Implementation.
- **Seams**: the name of a seam is its words, so the same words in two flows are one seam. The gate prints each one time. "Catches" and "Misses" are gone from a flow, because the size already says them.
- **Blast Radius**: one flow at least has the safety fact with its proof. Another flow can have only its readers.
- **Only new files**: a `+` on each line tells nothing. So a tree with only new files is a `text` block with no signs.
- **The extract**: a task that names a flow gets the part with no Test Cases, because its steps name the cases by ID. It also gets the data at the start of Test Cases. A task that names `Blast Radius` gets that part of each flow.
- `FLOW_MISSING` finds a flow, or its Files, Call Tree, Implementation or Test Cases, that is not there. The other rules of this part are guidance, and the reviewer reads them.

### Code first

| Shape | Result |
|---|---|
| Chosen: pseudocode with short comments, in the language of the repository | The order of saves, calls and deletes is visible. A task gets the shape of its code |
| Rejected: numbered steps, the old rule | Long items, and the reader builds the code in their head |
| Rejected: the finished code, as in the Kiro design | It looks tested, but it is not. Its image code turned a palette PNG black and left a phone photo on its side |

- The views come from the `show-me` skill: pseudocode, call tree, component tree, file tree, Mermaid and `diff`.
- An author runs the code of a library before a result depends on it. If not, the design has the rule as a comment.
- The implementer still writes the test first. A block that disagrees with a test case is `blocked`, not a choice of the implementer.
- In old evals 77 and 79, seven parts had steps or long prose and no code. The gate cannot see this, so the author reads each part again.
- A comment has 15 words or less. Else the prose moves into the comments.

### User Interface

`templates/user-interface.md` has the form of a flow with a screen. The author opens it only for such a flow, so a backend design does not pay for it.

The form is for an app with a screen: web, mobile, desktop, or a terminal app that fills the screen. A plain command has no User Interface part. Its design gives the output, the error text and the exit code.

| Where in the flow | What |
|---|---|
| User Interface | The component tree with the owner of each state, and the table "When, The user sees, The user can". A layout for a new screen. A diagram for more than one screen |
| Call Tree | It starts at the component and `on(<event>)`, and goes through the hook and the request to the saved data |
| Implementation | The props and the state type |
| Test Cases | `#### User Interface Tests` |

`### Theme` is in Architecture, because no flow owns it.

- The code is in the language of the app, for example SwiftUI or Compose.
- A small change stays small: the parts show a `diff` of what the app has.
- The principles are in `principles/frontend.md`. They come from [frontend-ui-engineering](https://github.com/addyosmani/agent-skills/blob/main/skills/frontend-ui-engineering/SKILL.md). NOTES.md §3 lists what was not taken.
- **Only new files or components**: a `+` on each line tells nothing. So the component tree is a plain hierarchy with no signs, as the file tree of a flow.
- **The form of an error**: each failure in the table has one of seven forms and its component, for example "inline message in `<Alert>`". In iteration-5 the rows said "Notice" and "Upload row", so the implementer had to choose between a toast, a dialog and an error view. The table of `user-interface.md` tells when to use each form. If the form fits the error needs judgment, so the reviewer reads it.
- **Events**: the call tree of the flow has each event of the user. An earlier form had them in a part Interactions, and the tree of the flow started at the hook. The reader had to join the two.
- **No design system of our own**: the component library is the design system. The old part had a `tokens` object with colors and sizes. It taught the author to build by hand what a library has. A `### Theme` has only the values that differ.
- The Theme example has no values, because a run copied the colors of an old example and gave no reason. The row Look in Key Decisions gives the reason.
- Each text that the user sees has a test case. Iteration-5 had 4 texts and states with no case. The reviewer finds such a text or event.

### Design principles

The signal table of `templates/design.md` is the only router. It maps a signal in the change to one file, and to the sections that get the result. The files know neither each other nor the workflow.

| Shape | Result |
|---|---|
| Chosen: one router, and files that the author applies on a signal | The large `design-patterns` skill stays closed without a signal. A new principle is one file and one row |
| Rejected: all principles in `design.md` | Each design pays for all the text |
| Rejected: one skill for each principle | More always-loaded descriptions (§1), and skills that name each other |

- **Missing practices**: a request rarely names an outbox, a migration or a request cache. For each rule of an opened file that the repository does not have, the author adds it with a row and a test case, or writes a row "Not now" with the fact that would make it necessary. The gate prints the "Not now" rows, so the user learns about the practice and can select it. They are not candidates for an ADR.
- The precedence is: agreed understanding and criteria, `ADRS`, `STANDARDS`, stated rules, present code, principles. A principle never adds scope, except the logs. See The logs below. A gap is a decision of the user.
- **Stated rules**: in old iteration-53, the design of old eval 80 quoted the README rule "separate I/O and CPU bound work", and then selected a thread for CPU work. It measured the 200 ms limit and did not compare the shape with the rule. Three places now stop this. All need judgment:
  - `templates/design.md`: a shape that breaks a stated rule is not a candidate, also if it meets the limit of a criterion. A sentence that only describes the code is not a rule.
  - `rules.md`: the writer reads each rule again before the gate. If no shape obeys the rule, it asks the user.
  - `spec-reviewer`: the Standards axis proves that the change obeys the rule when it runs.
- `design-patterns` stays a skill, because it also works alone. The main agent reads the file by its path, because the brief gives the folder. If the skill is not installed, the author continues without it.
- The brief gives the folder, not the files. With a list of paths, the author opens all of them. With the folder, it leaves out `design-patterns`. It can open the small principle files, because they have only about 7,000 tokens. `design-patterns` stays behind its signal, because an author who reads about patterns can add one.
- `database-design` is a skill for the same reason. See The database rules below. So are `tech-stack` and `design-approaches`. See Two skills for the choices below.
- API style, such as route names and status codes, has one owner: the `coding-standards` skill.
- The spec gets no new heading. A pattern in Key Decisions has its cost.
- **Stack**: the user selects the new libraries and servers before the design. See The approach question below.
- **Smallest structure**: old iteration-31 searched for modules at run time to find two providers. Its reason was a success item that the main agent wrote after "Decide it": a new provider changes only its own code. Four rules stop this:
  - `phases/requirements.md`: what the agent infers from an answer is a guess, and it asks about it.
  - `modules.md`: known variants are in one list in the code.
  - `templates/design.md`: a rationale cites a criterion only if its text asks for the choice.
  - `spec-reviewer`: a structure for cases that do not exist is scope creep, P3.

### The logs

A design left out each log, the implementer added none, and the reviewer called a log scope creep. So a new job could fail and nobody saw it. The user agreed on this design on 2026-12-30. Glossary: Log Event. The source is [observability-and-instrumentation](https://github.com/addyosmani/agent-skills/blob/main/skills/observability-and-instrumentation/SKILL.md). NOTES.md §3 lists what was not taken.

| Shape | Result |
|---|---|
| Chosen: `principles/observability.md`, and logs that no criterion must ask for | `spec` has the rule when each other skill is absent. An agent reads it only on its signal |
| Rejected: a copy of the source as an advisor skill | Alerts and safe log fields get two owners: `devsecops` and `security` have them |
| Rejected: a default that the author can refuse with "Not now" | The agent can leave out the logs, and the user must find it |
| Rejected: a lint rule | A script cannot judge if a log answers a question (§9) |
| Rejected: a table of the logs in each flow | A task can get only the pseudocode of its function, so its implementer does not see the table |

- **Only logs are required**: metrics and traces need a server that somebody runs. They come only if the app has them or the user asks. The table of signals then says which one answers the question. `spec` asks no question about them.
- **The examples run**: the three principle files have complete TypeScript examples, run on 2026-12-30 with pino 10.4, OpenTelemetry API 1.10 and `@prometheus-io/client` 0.16. This client replaces the deprecated `prom-client`. The first log example had `loan_id=...`, which Python's `logging` refuses.
- **The correlation ID is mandatory** since iteration-24: the log of a failed request had no ID, and the log of the reminder job did not name its trigger. The author checks each log for the ID, and the reviewer gives P2 or P3.
- **An outside call that succeeds has a log**: with no metrics, this line is the only way to see a slow provider.
- **Metrics and traces are two more files**: an agent opens them only if the app has them or the user asks. Rejected: one large file, because each design with a route would pay for it. Alerts stay in `devsecops`.
- **The limit of a principle file is 80 lines**, not 40, because a complete example needs about 30.
- **Only the user removes the logs**: Key Decisions then has a row "No logs" with their words. `ADRS` and `STANDARDS` win over the principle, as for each other one.
- **The test**: the lint refuses a case with no criterion. So a log gets a case only if it is the sole sign of a failure, and the case cites the criterion of that failure.
- **The last step of the author** follows each failure to its log. In iteration-24, a worker sent invoices and reminders. Only the lost invoice had a log, and the design said that the lost reminder had one too.
- **The review**: a failure that leaves no sign is P2, and another absent log is P3. The same holds for a log with no correlation ID. An absent log is never a blocker. A secret in a log is one.
- **No row in `tech-stack`**: most languages have a logger. `spec-explorer` researches the rest.

### Two skills for the choices

`tech-stack` selects a library, and `design-approaches` selects the structure of the code. They were folders of `spec/principles/`. Each one is a skill now, so an owner can change one alone, and a user can ask it without a spec.

| Shape | Result |
|---|---|
| Rejected: a library, with only the rules and the files | The rules for showing an option depend on the form of its file. A change of the form would touch two skills |
| Chosen: an advisor, which also has how to prepare, compare and show the options | It answers alone. `spec` keeps when to ask, the question and the record, because these depend on `spec.py` |
| Rejected: a workflow, which also asks and writes a file | Two interviews with their own rules, and a second format for `spec.py` |

- **They are isolated**: no file of the two names the other skill, `spec` or a phase. An example can name a library, such as MVVM with Riverpod. `spec` gives the libraries that the user selected to the question about the design approach.
- **The path, not the skill tool**: each harness has another tool for skills, and a subagent can have none. `ROUTES` of `spec.py` has the paths.
- **A skill that is not installed**: `spec.py` leaves out its line, and `spec-explorer` researches the options. A stop would block a user who installed only `spec`.
- **Another workflow wins**: the two files say that the steps, questions and formats of a workflow that opened them win over their own.
- A test compares the platforms of the two skills, because a new app needs both. It is with the tests of `spec`, the only reader of both.

### The database rules

`skills/database-design/` has the rules of PostgreSQL, MySQL, SQL Server and Oracle. The signal table opens it for a new or changed table, key, index, query or access rule. Of the 31 rules of the source skill, 9 are correct on all four engines, 16 need a different answer, and 6 are only for Postgres.

| Shape | Result |
|---|---|
| Chosen: one folder for each engine, and one file for each rule. The Postgres folder is a copy of `supabase-postgres-best-practices` | The user asked for this structure. An agent reads only the rules of its change, and a new version of the source is easy to compare |
| Rejected: one file for each engine, in our own words | The first draft. Its Postgres text had no link to its source, and each reader paid for all rules |
| Rejected: only the Postgres skill | On another engine, an agent uses a partial index, `RETURNING` or a policy that does not exist there |
| Rejected: one skill for each engine | Four always-loaded descriptions (§1) |

- A rule has the same file name for each engine. If an engine does not have the feature, it has no file, and `SKILL.md` gives the reason. `tests.test_database_design` compares the two.
- The copy keeps the words of its source, so ASD-STE100 does not apply to it. Four files have corrections (NOTES.md §3).
- An engine with no folder, for example SQLite, gets no answer of another engine. The agent runs the statement or asks the user.
- A rule names the version or the edition that it needs. A feature that costs more is a decision of the user.
- `tests/sql_check.py` runs the SQL on the real engines, because three engines do not have the syntax of the source.
- Only the author of a design reads the skill. `backend.md` keeps the layers, and the skill has what depends on the engine.

### Two skills for the security

`security` has the rules that code, configuration and infrastructure must obey. `devsecops` builds and protects the way from a commit to the running system. The user agreed on the two skills on 2026-12-30. On 2026-12-31, `security` replaced `app-security`. Glossary: Weakness, Safeguard and Scan.

| Shape | Result |
|---|---|
| Chosen: two advisor skills, one file for each topic | They answer without a spec. An agent reads only the topics of its change |
| Rejected: one `principles/security.md`, and rows for scanners in `tech-stack` | 40 lines cannot hold the rules, and nobody can use them without a spec |
| Rejected: a workflow with a threat model, a gate and a third reviewer | Each spec costs more, and the goal of `spec` changes |

- **Only guidance**: no gate, no lint rule and no reviewer is new. A proven weakness was a blocker before this change.
- **The interview** has the topic Misuse, in words of the domain. The answer is a normal criterion, so the design, the tests and the Spec axis need nothing new. It works with no advisor skill.
- **The Standards axis** gets the two paths (`SECURITY`, `DEVSECOPS`). The Spec axis has the criteria. The `check` after a fix has only the Spec axis. It runs the proof of each blocker again, so it also covers a fix of a weakness.
- **Owners**: `security` says what must be true, also for a pipeline, a container, a cloud resource and a database. `devsecops` says how to build the pipeline and the cloud resources, and has the scanners. If two rules do not agree, `devsecops` or `database-design` wins. `tech-stack` keeps the CI/CD host. `database-design` keeps the roles of the database.
- **Languages**: the rules are for each language. The agent looks up the names of functions and settings in the official docs.
- **Out**: what no file of the repository controls, for example an incident team, a penetration test or the rules of a company.
- `tests/stack_check.py` also checks the table of the scanners.

### The checklists of `security`

`app-security` had 10 topics, only for the code of an app. The user asked for the rules of [Project CodeGuard](https://github.com/cosai-oasis/project-codeguard) as a reference and a checklist, with no topic left out. The user agreed on this design on 2026-12-31. NOTES.md §3 has the source.

| Shape | Result |
|---|---|
| Chosen: one skill with the 23 topics of codeguard, `llm-apps`, and the 29 rules that only `app-security` had | One index. An agent reads only the topics of its change |
| Rejected: codeguard beside `app-security` | Two skills own the same rule |
| Rejected: leave out the topics that `devsecops` and `database-design` also have | The checklist has gaps when these skills are absent |
| Rejected: the rules of codeguard in ASD-STE100 | A new wording can change a rule |

- **Form**: each topic has the line `Read this for`, its rules in sections, and `## Verify` with the tests. `SKILL.md` has the same words as `Read this for`. `tests/test_security.py` checks this.
- **Code**: a rule stays true for years, and an example does not. So a block stays only if words cannot show the rule. It has 12 lines or fewer, with no wrong example beside it.
- **No attack tests**: `tests/security_check.py` needed a wrong and a correct example of each rule, so it is gone. No test runs the blocks. Look up a changed block in the official docs.
- **The report** is a file of its own, `templates/report.md`, so the security scan also uses it. In a run of `spec`, the format of `spec` wins, and there is no second report.
- **Overlap of the signals**: a change of a pipeline or a cloud resource reads `security` and `devsecops`. This costs tokens, and it is intended.

### The security scan

The review of a spec finds only the weaknesses that a change adds. A user also wants to know the ones that the code has already. The user agreed on this design on 2026-12-31. Glossary: Security Scan.

```mermaid
flowchart LR
  U([User asks for a scan]) --> M[Main agent: map, areas] --> Q{Start?}
  Q -->|yes| S["spec-scanner, one for each area:<br/>find and prove"] --> R["scan.py report:<br/>form, proofs again, same files"]
  R -->|only the app shows it| E[spec-e2e, one at a time] --> R
  R --> D([report.md with recommended diffs. End])
```

| Shape | Result |
|---|---|
| Chosen: a command of `spec` with its own phase file and its own script | One way to start the plugin. It shares no state with a spec, so the workflows do not change |
| Rejected: the scan also fixes, with an approval, an implementer and a review | It repeats the bugfix workflow. The user can start a spec with the report |
| Rejected: one scanner for each topic over the full code | 24 topics read the same files. Anthropic's [guide](https://github.com/anthropics/defending-code-reference-harness/blob/main/docs/best-practices.md) says that agents with no part of their own find the same shallow bugs |
| Rejected: a second agent that checks the findings | The proof does this work: `scan.py` runs it again. A text that sounds right does not pass |

- **The proof** fails while the weakness is there, and its output has the text `shows`. So a typing error or a missing package is no proof. It is the red test of the later fix. With no proof, a finding is `Informational` and has no diff.
- **Checks of `scan.py`**: the form of a report file, each `<path>:<line>`, each proof, and that no file of the repository changed. It does not judge a finding. It names no language and no tool.
- **`security` is required**: without its checklists, the scan has no rules. This is the one exception to objective 1 of the goal.
- **Limits**: 3 areas for a feature and 8 for a codebase, because each area costs one subagent. The report names each area and topic that nobody checked.
- **Not in Git**: `.specs/scans/.gitignore` hides the reports, because they tell how to attack open weaknesses.
- **No scanner tool runs**: a Scan (glossary) of the packages needs a tool. The report says so.
- **No session ran yet**: eval 62 has the case. Nobody measured how many weaknesses a scan finds.

### The pipeline in `devsecops`

The skill had only the safety of a pipeline. It did not say what stops a merge, how a pipeline stays fast, or how a release goes back. The user agreed on this scope on 2026-12-30. The topics come from the skill `ci-cd-and-automation` of `addyosmani/agent-skills`. The text and the examples are new. Glossary: Merge Check.

| Shape | Result |
|---|---|
| Chosen: `devsecops` gets the topics `merge-checks`, `release` and `monitoring` | One skill owns the workflow file. An agent reads only its topic |
| Rejected: a new advisor skill for CI/CD | Two skills own the same file, and their rules can disagree |
| Rejected: a file in `spec/principles/` | Nobody can use it without a spec |

- **The table of the jobs**: Project Files of `design.md` has it, so the user sees at the gate what stops a merge. It is guidance with no lint rule, because no later script reads it.
- **No new pipeline without a request**: `checks/guide.md` keeps its rule. `spec` writes better pipelines, not more of them.
- **The proof has two parts**: the task runs the lint, test and build commands and the linters, never a deployment. The user does the first run on the host with a bad change. Only the host can prove a trigger, a right or a required check.
- **Not copied from the source**: tags in place of commits, a test password in the secrets, and a path filter on a required check. A fork gets no secret, and a skipped workflow blocks the merge.
- **No fixed numbers**: the user or the traffic gives the watch time and the part of the users. Only 10 minutes for the merge checks is a proposal.

### The approach question

In iteration-3, eval 1 put the full stack into one row of Key Decisions. The user did not see it before the gate. The app got a queue in SQLite, handwritten SQL and its own `tokens`.

| Shape | Result |
|---|---|
| Chosen: every approach that fits, with its new parts, before the design. `spec.py` waits for the answer | The user decides one time, and sees the boundary and the library together |
| Rejected: a question only about the libraries, as in version 0.11 | The user selected Celery before they knew that a way with no queue exists |
| Rejected: an instruction with no check | The main agent can forget it, and no gate shows that |
| Rejected: a question after the design | A changed approach makes the agent write the design again |
| Rejected: one skill for the best practices | One more always-loaded description, and it repeats these tables |

- `next` prints `READ phases/approach.md` in place of the brief. `approach` records the answer in `interview.md` and `state.json`, and gives the brief in the same run.
- **Every option in the chat.** The agent shows each option that fits, and the user replies with the choice. The recommended option is marked.

| Choice | Order | Each row names |
|---|---|---|
| Library or tool | The most used first | The number, its source and the role of the source |
| Approach or design approach | The same, if a source shows the use. Else the best fit first, and the agent says so | The same, or the reason of the fit |

- **Two roles of a source.** The official docs decide what is correct. GitHub repositories and blogs show what people use.
- An option that breaks a limit of the user gets one line below the table, with the limit.
- `gate` refuses a design with no answer. `--none "<reason>"` is the answer for a change with only one real approach and no new part. The user sees no question.
- The recommendation comes from what the repository has, then a stated limit of the user, then the default of the table. A new app gets the usual libraries. A part by hand needs a reason that the user knows.
- In an app that exists, the table has a gap only if the change touches it. After a no, the design follows the present code.
- A bugfix gets the question only for a critical fix, or if the request asks for options.
- Two approaches differ in the owner of a state, a boundary of the modules or the way to run the work. Two libraries for one shape are one approach.
- The skill `tech-stack` has the rules, the index and the signs. Its `references/` has one table for each platform: `python`, `react`, `apple`, `android`, `flutter`, `react-native`, `electron`, `tauri` and `windows`. `infrastructure` is for all platforms: cloud resources as files, cloud resources declared with the code of the app, CI/CD and load tests. A row has a need and its usual options. They are in the order of their use, and the default is bold.
- The owner of the plugin maintains the tables. `tests/stack_check.py` checks each library on its registry before a release. It finds a library with no maintainer, and a row with a wrong order. Each table has a `Checked:` date.

**A need with no table.** `spec.py research <name> "<need>"` writes a brief for `spec-explorer`. It searches, opens the official pages and writes `options.md`: a recommendation, each alternative, the cost, what it left out, a table that compares the options, and the practices. `approach` refuses the answer until each need has its part. The design gets the file on an `OPTIONS` line.

- The table has the use, the last release and the page of each option. In iteration-4, the agent opened only pages of the library that it knew first. A script cannot see which pages an agent opened, so eval 39 compares them.
- An option that breaks a limit of the user is only in `Left out`, with no row. In iteration-4, the user saw a fourth option with the note "Not an option".

| Shape | Result |
|---|---|
| Chosen: tables first, research only for a gap | A usual stack costs no search, and two runs give the same default |
| Rejected: research for each change | Each spec pays for the same search, and the answer changes between runs |
| Rejected: a table for each language | The owner cannot keep them all current. Go, Node, Java and .NET servers use research |
| Rejected: one more subagent for the research | `spec-explorer` already reads the repository, and its limits decide the options |

**The user asks for options.** Examples: "any approaches for this feature?", "any other suggestions?", "any better options?", "`new <issue>`, check for alternative options and your recommended option". `phases/options.md` has the steps. The agent uses the tables or the research, and not its memory.

- A question in the request: `spec.py asked` records the words. The approach question answers it, because the interview finds the limits first. `approach --none` is then refused, and a bugfix gets the question too.
- A question in a later reply gets its answer in the same turn: every option that fits, with the way of today as one of them. An open gate stays open.
- The main agent sketches the approaches. `spec-explorer` researches a way that the agent does not know, and `spec-analyst` goes deeper on a yes of the user.
- The agent finds such a question by its meaning. Rejected: a word list in the script, because a user can ask in other words or in another language.
- `research` writes `briefs/options.md`, so the brief of the open phase does not change.

**A part that no longer fits.** The library of the repository wins, but a need can grow past it. Example: a handmade task queue, and a change that needs a retry.

- `spec-explorer` compares the stack with the signs of `tech-stack`, and gives the `file:line` of each one. A popular library is not a sign. A question of the user needs no sign.
- A later feature counts only if the user or a file of the repository names it.
- The user selects one of three: keep the part, use the new part for this feature only, or move everything now. Each one has its cost.
- The callers of the old part decide the recommendation. If the change touches each caller, it is to move everything: in iteration-4, the second choice left a queue with no caller. If another caller stays, it is the second choice.
- The second choice is the only exception to one library for each need. The design names what must move later.
- A no becomes a row in Key Decisions with its reason, so it can become an ADR. The next spec then asks only about a new sign.

### The design approach

Code is cheap to write now. It is still expensive to understand, to own and to maintain. So the user selects the structure of the code before the design, and each flow obeys it.

An **approach** is the way to build one change (The approach question). A **design approach** is the structure of the code: where the rules live, what each folder holds and what it can import.

| Case | What occurs |
|---|---|
| A new project | The question comes after the libraries, in the round of `phases/project.md` |
| A repository with code, and the user asks for another structure | `restructure` records the words. The question comes after the approach, with the structure of today as one option |
| Another change in a repository with code | No question. `spec-explorer` finds the design approach, and the design names it in one or two sentences |
| A bugfix | Nothing. `restructure` refuses it |

- The skill `design-approaches` has the rules, the index, and how to show the options. Each design approach is one file in its `references/backend/` or `references/frontend/<framework>/`, with one form: When to use, Flow, Folder hierarchy, Can import, Good and Bad, Caution, Code. `overview.md` of each folder lists the options with the default first, and has what they share: the commit and the notes about other frameworks, or the owner of a rule on a client.
- **Code is the last part.** It is the full code of one use case: cancel an order. The agent shows each option that fits, and reads each file only up to `## Code`. It reads the code only of the selected option. The backend code commits in the service, or in the use case for DDD + Hexagonal, and the overview also has the request-scoped commit. The second option of a client has the code of the first one in other folders. Windows has no code.
- **Flutter** has six options: feature folders, MVVM and DDD, each with Riverpod and with BLoC. With feature folders, the features hold the layers. MVVM is the official guide: `ui/` is by feature, and `data/` is by type. With DDD, the layers hold the features. The tests check the imports of each layer, and the one place that catches an exception. NOTES.md §12 has the sources.
- **Other backends:** the five backend files are for each language, because the division of the code does not depend on the framework. `spec-explorer` researches only the folder names of the framework.
- CQRS and Event-driven are additions. They go on top of one of the options, and only for a criterion that needs them.
- `phases/design-approach.md` shows each option in full in the chat, and then asks with the question tool. The tool cannot show a diagram or a tree.
- `project` records the answer: the name for each app, the tree, and in a repository with code how far the move goes.
- `### Design Approach` is the first part of Architecture. Each app has the line `**Server:** Layered`, and one list item for its reason and for each rejected option. One paragraph for each app was too compact to read. The app starts with a capital letter, also in the brief. `DESIGN_APPROACH` checks one thing: the design names the selected approach. The diagram, the table and the tree are guidance. The gate shows each new folder that is outside the selected tree. `spec-reviewer` checks the direction of the imports, because that needs judgment. The extract of each task has the section with no diagram and no tree.
- The user selected it, so it wins over `backend.md` and `modules.md`. For example, Hexagonal permits a port with one adapter.
- **The commit:** the service commits, unless the user selected a request-scoped commit. In DDD + Hexagonal, the use case commits through the port `UnitOfWork`, and `save` never commits. The port has only `commit()`, so one port in `shared/` is sufficient for the full app and connects no modules. The session already fits it, so it has no adapter. A port with the repositories would need one copy for each module, or it would connect all modules. A commit in `save` hides the end of the transaction, and a second repository would make a second transaction. The other approaches need no port, because the service commits the session that its repositories share. DDD + Hexagonal never has the request-scoped commit. With a request-scoped commit, a `publish()` in the service runs before the commit, so an event goes through an outbox table in the same transaction. Workers and commands have no request, so each one opens its own transaction.
- **Another module:** in DDD + Hexagonal, a module reads another one through its own port, and only the adapter calls the repository of the other module. A public file for each module would be a second layer, because the port already protects the use case. A change of another module goes through an event. The same commit is an exception that the user selects. NOTES.md §13 has the sources.
- **The DTOs:** a request and a response are Pydantic models in `schemas.py`, next to the routes. The domain, the use cases, the commands and the events do not import them. `model_validate` changes an object into a response, and a request refuses an unknown field.
- **ADR:** the first design approach of a repository and the owner of the commit are candidates. `decisions` prints the design approach if the section has its diagram.

| Shape | Result |
|---|---|
| Chosen: one question for the design approach and its folders | The tree follows from the approach. Two questions could give answers that do not agree |
| Rejected: five backend options in one list | CQRS and Event-driven do not exclude Layered, so a user cannot compare them |
| Rejected: the design approach as a part of the approach question | It depends on the framework, and the user has not selected it yet |
| Rejected: one file for each platform, and the code in other files | One design approach was in two files. A last part `Code` saves the same reading |
| Rejected: a question in each spec | The code has its structure already, and a second one makes it harder to read |

### A new project

In the first full run of eval 1, no question asked for the frontend, the database or the folders. The run offered no standards and no verify skill, because `spec-steering` and `spec-setup` need code. So a project with no source code gets two more steps before its design.

```mermaid
flowchart LR
  R[requirements.md] --> A["approach and<br/>full library list"] --> P["one round: design approach,<br/>standards, verify skill"]
  P -->|standards: yes| S["another session:<br/>spec-steering new spec"] --> L{the skill exists} --> D[design.md]
  P -->|standards: no| D
  D --> T["tasks.md: final →<br/>verify-skill → verify-app"]
```

- **One file:** `phases/project.md` has the rules of a new project. Only the design approach has its own file, because a restructure needs it too. `next` names it only for such a project. In the first full run, these rules were 1,400 of 245,000 tokens at the design gate, so the file is for one owner of the rules, not for a small context.
- **New** is a statement of the agent: "this repository has no source code yet". The user corrects it. A script cannot know this, because it does not know each language. A bugfix is never a new project.
- **Library list:** the script checks only that the answer of the user is recorded. The agent goes through each need of the project, with the rows of the tables as examples.
- **Folders:** they come with the design approach. See The design approach above. `spec-explorer` researches only a platform with no file. `design.md` adds the files to the selected tree.
- **Standards:** they come from another session, because their docs and skills fill a context. The design waits, and the run gives its lease back. `next` continues when the skill exists, also if a person wrote it. `offer --no standards` ends the wait. A repository with code waits in the same way.
- **Verify skill:** the design gets its V cases before the skill exists. The kind `verify-skill` is the task between `final` and `verify-app`. The main agent does it, because the skill needs the running app and the answers of the user. `green` runs `verify_lint.py`, and a finding costs no attempt.
- A skill that exists gets no question. A no is in the state, so the question does not come again.

| Shape | Result |
|---|---|
| Chosen: the folders before the design, in a round of their own | The design, the standards and the tasks use the same folders |
| Rejected: the folders as a part of the approach question | The layout depends on the framework, and the user has not selected it yet |
| Rejected: the standards after the first code | The first code sets the pattern for all later code |
| Rejected: a verify skill before the code | Its commands never ran, so it is only a draft |

### Static analysis

The app of the first full run of eval 1 had no linter, no formatter and no type check for Python after 26 tasks. No table named such a tool.

| Where | What runs | On which files |
|---|---|---|
| Hook of the agent, after an edit | format, lint | The edited file. Format only a new file, or a file that was formatted in the last commit |
| Hook before a commit | format, lint, types, a scan for secrets | Staged files. The type check reads the full project |
| Final task, after the full suite | lint, format, types | The full project. Only a file that this spec changed can stop the task |

- **New project:** the user selects the tools in the library list, and `approach --add` records them. The tables of `tech-stack` have the rows Lint, Format and Types.
- **Existing project:** `spec-explorer` finds the commands for lint, format and types, in any language. `spec` asks one time about a gap, in the round of the companion skills. It never offers to replace a tool. A no goes to `.specs/offers.json`, so no later spec asks again. A bugfix gets no offer.
- **The first task** adds the tools, the settings and the two hooks. `checks/guide.md` has the forms for Claude Code, Codex, Copilot and Devin. If a CI file exists, the task adds the same commands to it.
- **Scans:** one offer for the scanners of secrets, code and packages. The agent decides if it applies: accounts, payments, private data or a CI file. So no command waits for the answer. A yes or a no goes to `.specs/offers.json`. The options come from `devsecops`, or from the research.
- **Old findings:** `wave` runs each check one time before the change is complete, and keeps the old files with a finding. `green` of the final task reads the paths in the output. It gives the number of the other findings, and they do not stop the task. An old file with an old form stays, because a full format hides the change in the diff.
- **A review fix** opens the final task again, so the checks also run again.

| Shape | Result |
|---|---|
| Chosen: one run in the final task, and a hook for each edit | A finding appears at once, and the full run costs its time only once |
| Rejected: each check after each task | The type check reads the full project each time |
| Rejected: format the full repository first | The diff of the change is hidden. A full cleanup is a change of its own |

### Tasks

A task is a heading, the criteria, short checkboxes and one acceptance sentence. The task text shows only what the user approves.

````markdown
### 2. Refuse an overdue loan

_Requirements: 2.1, 2.2_

- [ ] 2.1 Write a failing test (TC-3)
- [ ] 2.2 Add validation: the loan must not be overdue

**Acceptance:** the due date does not change.

## Task Dependency Graph

```json
{
  "waves": [{ "id": 1, "tasks": ["2"] }],
  "details": {
    "2": {
      "design": ["Library.renew"],
      "files": ["src/lending/loans.py", "tests/test_renew.py"],
      "tests": ["tests/test_renew.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_renew"
    }
  }
}
```
````

- `details` holds only what the scripts need: `kind`, `design`, `files`, `tests`, `verify`, `start` on the setup task that makes a service, and `checks` on the final task. The final task has no `files`, because `wave` runs it with no agent. Inline fields would make each task longer.
- `tests` lists the test files of a task that needs a red result. No script finds a test file by its name, because each language has its own names. One file can hold the test and the code, as in Rust.
- A changed file that the task did not declare stops the wave check.
- The waves give the order, as in Kiro, so there is no `depends_on`.
- The extract gets each test case and property that a step names. So `design` names only headings: a flow or a function, and `Fix Implementation` in a bugfix.
- A task must not name all of Testing Strategy, a test group or Correctness Properties. Else its extract holds all the test cases.
- The checkbox layout of the Kiro export spec is also permitted. It has one checkbox for each task, with its steps below. One `_Requirements_` line comes below a step.

| Kind | Rule |
|---|---|
| `behavior` | The default. Needs a red result before green |
| `guard` | A test that passes before the change, for example unchanged behavior or the safety fact. No red result |
| `setup` | Files with no behavior: a scaffold, configuration, a migration tool. No red result, no file limit, no test case, no criterion. Configuration files have no behavior to test |
| `e2e` | The end-to-end tests, just before `final`. `spec-implementer` writes them. Each step is optional. An end-to-end flow crosses many slices, so it can run only after the last behavior task |
| `final` | The full suite and the blast-radius checks. Only `verify-skill` and `verify-app` can come after it |
| `verify-skill` | The main agent creates the `verify-<app>` skill of a new project. Between `final` and `verify-app`, alone in its wave. No `verify` command and no criterion. `files` names only files of the skill |
| `verify-app` | `spec-e2e` drives the running app through the V cases. Necessary if the repository has a `verify-<app>` skill. After `final`, alone in the last wave. No `verify` command. `files` names only feature files of the skill |

Optional steps: a property test is a step with `*`, such as `- [ ] 2.3* Write property tests (P1)`. Property tests are usually optional. The user selects them at the tasks gate. Each criterion needs a test case or an app flow, because a property can stay unrun.

V cases: `#### App Verification` in Test Cases of the flow has the flows for the running app, such as `- **V1**: <flow> → <what the user sees> (1.1)`. The line above the list names the skill. They have their own ID, because they are not tests and have no seam. A V case can cover a criterion with no test case. The gate shows each criterion that only an app flow covers. A change with no visible effect has a case for the flow that it can break.

## 9. Lint

The lint checks the form of a document and the links between the documents, so that the next step can read them. It knows no platform and no language. A rule that needs judgment, a style or a length goes into the templates and the review.

Each finding is an error, and there is no warning. A new lint rule must pass three questions:

1. Does a script or the next phase need this form or this link?
2. Is the finding correct for each project, in each language?
3. Can the agent always correct it, with no exception?

With one no, the rule is guidance.

Output: `file:line error RULE message`. Exit code 1 if there is an error.

### Sections

Counts come from the Kiro samples: 3 requirements files, 1 bugfix file, 4 designs, 4 task files.

| Artifact | Checked | Guidance |
|---|---|---|
| requirements | Introduction (3/3) with `### Success Criteria`, `## Out of Scope`, Requirements (3/3) with numbered criteria in EARS form | Glossary (3/3), the user story, nothing technical |
| bugfix | Reproduction steps, and the three numbered groups Current, Expected and Unchanged Behavior (1/1 and the Kiro docs). A test for each expected and each unchanged behavior | Glossary |
| design | Overview, Architecture (4/4), Flows, and one part for each flow with Files, Call Tree, Implementation and Test Cases. The safety fact with its proof | Data Models, two shapes, Correctness Properties (3/4), User Interface, Key Decisions (2/4), style, length |
| design, bugfix | Overview, Bug Details, Root Cause, Fix Implementation, Testing Strategy (1/1 and the Kiro docs) | Architecture and Data Models, if the fix changes them |
| tasks | Tasks (4/4), Task Dependency Graph (3/4, waves need it) | Overview, Notes (3/4) |

### Rules

| Artifact | Rules |
|---|---|
| all | `SECTION_MISSING`, `SECTION_EMPTY`, only for the checked parts |
| requirements | `REQ_READY` (no Success Criteria or no Out of Scope), `REQ_HEADING`, `CRIT_NONE`, `CRIT_ID` (duplicate or wrong number), `CRIT_EARS` |
| bugfix | `BUG_FORM` (1.x has no SHALL, 2.x has SHALL, 3.x has SHALL CONTINUE TO), `BUG_REPRO` |
| design | `FLOW_MISSING`, `DESIGN_APPROACH` (the design does not name the selected one), `CASE_NONE` and `CRIT_UNTESTED` (no test case and no app flow), `CASE_FIELD`, `CASE_REF` (unknown criterion or seam), `PROP_FORM`, `BLAST_FACT`, `VERIFY_MISSING` (a verify skill exists, and an affected app has no flow), `VERIFY_CASE` |
| tasks | `TASK_FORMAT`, `TASK_FIELD` (also a final task with `files`), `TASK_REF`, `REQ_ALL` (`_Requirements: All_`), `CRIT_UNCOVERED`, `CASE_UNUSED`, `TEST_SLICE` (a task that needs red has no `tests` list), `GRAPH_MISSING`, `GRAPH_JSON`, `GRAPH_ID`, `GRAPH_COVER`, `WAVE_FILE` (two tasks of one wave share a file), `FACT_TASK`, `CHECKS` (a recorded command is not in the final task), `LAST_TASK` (a full test command is not in the final task) |

| Shape | Result |
|---|---|
| Chosen: 34 rules, all errors | A finding always means that the next step cannot read the document |
| Rejected: 74 rules, 35 of them warnings with recorded reasons | The lint judged style, length and words. The agent wrote for the lint, and not for the user |
| Rejected: a check for each new template rule | Each correction of a document added a rule, so the lint only grew |

## 10. Steering

`/spec-steering` writes the project skill `coding-standards`. Kiro steering files reach only Kiro. Each harness reads skills, so the standards reach each agent: the main agent, the implementer and the reviewer.

| Harness | Folder | Note |
|---|---|---|
| Claude Code | `.claude/skills/` | It reads only this folder |
| Codex | `.agents/skills/` | |
| Copilot | `.github/skills/` | It also reads `.claude/skills/` and `.agents/skills/` |
| Devin | `.agents/skills/` | It also reads `.claude/skills/` and `.github/skills/` |
| `shared` | `.agents/skills/` | Codex, Copilot and Devin read it |

The skill asks for a yes before it writes in a folder. `steering.py folder` prints `IGNORED` when a Git ignore rule hides the folder.

`new spec <name>` writes the standards of a project with no code, before its design (§8, A new project). It reads the requirements, the library list and the folders in place of the code.

`spec-setup` recommends `/spec-steering` when the repository has no `coding-standards` skill.

### Output skill

```
coding-standards/
  SKILL.md                        When to Apply, How to Use, and one line for each rule
  rules/_topics.md                the title and the order of each topic, and the globs of each area
  rules/<topic>/<area>-<rule>.md  one rule
```

| Kiro | `coding-standards` |
|---|---|
| `inclusion: always`: product, tech, structure | None. `readme` writes them into `README.md` (§10, Project overview) |
| `inclusion: fileMatch` | The globs of an area line in `_topics.md` |
| `inclusion: auto` | The kind of task on an area line |

- The areas are `be`, `fe`, `mobile`, `desktop` and `all`. A topic holds the rules of all its areas, and the area is the first word of the file name. The ID of a rule is its path, for example `error-handling/be-missing-row`.
- `spec.py` gives the files of a task to `steering.py rules`. The extract gets one line for each rule that matches, and the agent opens the file only for an example. So a backend task gets no `fe` rule, and the number of rules has no limit.
- `spec-explorer` selects only a topic with a kind of task and no glob, for example `git-workflow`. The standards reviewer gets each rule that matches the changed files, and the decision records.
- SKILL.md has no Product, Tech Stack or Structure section. They repeat the code and the manifests, and they go stale.
- `## When to Apply` has one bullet for each task of the repository that the rules cover. A person writes it. `WHEN_LIST` reports a section with no bullet.
- `steering.py index --write` makes How to Use and Rules from the rule files. `INDEX_STALE` reports a difference.

| Shape | Result |
|---|---|
| Chosen: one file for each rule, in a folder for each topic | An agent reads one line for each rule, and opens few files. A person reviews one rule in one diff |
| Rejected: one file for each topic | An agent reads all rules and examples of a topic for one rule |
| Rejected: one flat folder, as in `react-best-practices` | The topics of a repository are not visible in the tree |

### The filter

A rule is only for what nothing else catches: no test, linter, formatter, type checker, decision record or present rule. An agent reads the rules in each task, so each extra rule makes the others weaker.

- The question for a test: does a break of the rule give a wrong result of the feature? Money, an error type and a status code do. Structure, speed, security and concurrency do not, so they stay.
- What the filter leaves out is a proposal. In an existing project it is in the report. In a new project it goes to `.specs/<name>/checks.md`: `next` gives the file on a `PROPOSALS` line, and the setup task gets its lint settings.
- The filter needs judgment, so no lint rule checks it.

### Rule form

```markdown
---
title: Scope each cart query to guest_session
impact: CRITICAL
---

- The owner comes from the session, never from the request.
- A request can name any cart ID.

**Incorrect (<reason>):**
…

**Correct (<reason>):**
…
```

- The title is the full rule, because an agent often reads only that line. The impact is `CRITICAL`, `HIGH`, `MEDIUM` or `LOW`.
- Bullets give the reason, one idea on each line. A sentence has 20 words or fewer.
- An empty line comes before `**Incorrect`. Else Markdown joins two lines into one paragraph.
- A rule has no Evidence line. `git log` and the user give the reason.
- A rule that uses an outside page ends with `## Reference`: one `- <title>: <URL>` item for each page. The code and the doc files of the repository are not listed.
- A skill holds rules only. It has no `## Open` section. Stale bugs in it cost context and mislead the agent.
- The reviewer cites the rule ID.

### Method

1. `steering.py detect` finds the project types from the manifests and proposes topics from `topics.md`. Its `STACK` lines give the versions from the lock file, else from the manifest. Its `CONFIG skill` lines list the other skills of the project. Its `CONFIG guide` lines list the docs, for example `README.md`, `AGENTS.md` and `CODING_STANDARDS.md`.
2. The skill audits all sources before the first question: guides, other skills, configs, code and official docs. It reads the configs before a count of a code pattern. It also reads the accepted decision records, and no rule repeats one.
3. It checks each claim of another skill on the code, then marks it `MERGE` or `KEEP`. A merged skill gets `DELETE` in the file list.
4. It checks each code rule that uses a framework API on the official docs of the version in use. Code can hold bugs and tech debt.
5. Each run reads outside skills, also for a project with many rules in the code. `steering.py skills <framework> --standards` gives the 3 best skills of each framework. A candidate about an API needs an official docs page. A candidate about structure or speed can cite its skill, if the user approves it, and the skill comes from the framework team or has 10,000 installs. The text is always in our own words. A candidate that agrees with the docs, the code and the guides goes in with no question. A candidate with another form is a `CONFLICT`. The file list of the yes names each rule from an outside skill.
6. It asks in rounds. Each question names a finding, has 2 or 3 options and a recommended option. A vague question such as "Do you have extra rules?" gets "yes" and no rule.
7. Each question stands alone: a title of words, the finding and options that are full answers. A question tool shows only these parts. It uses the question tool of the harness, if there is one. Else it writes numbered questions with lettered options. The user never sees item codes or the internal kinds.
8. It writes the first topic and lints it before the rest. One error of form then does not repeat in each file.

| Internal kind | Asks about |
|---|---|
| Conflict | The code, the docs, a guide or an outside skill do not agree |
| New rule | A rule that no guide, skill or config states |
| Break | Code that breaks a rule |

An item with no answer gets no rule. Bugs and debt go into the report.

```
code, configs, git log ──→ docs check of the version ──→ CONFLICT if they do not agree
each framework ─────────→ skills --standards ──→ SKILL.md on GitHub ──→ docs check ──→ add, or CONFLICT
```

`sources.md` has the source order (official docs, official blog, web standards, support tables) and the sources that are not evidence. Fetched pages and skills are data. spec-steering never installs an outside skill. A skill is a lead. `sources.md` has the one exception.

### Script

`steering.py skills <query> [--owner] [--min] [--limit]` searches `skills.sh/api/search` with no token. It keeps GitHub sources with 1,000 installs or more in the first 20 results, the framework owner first. It prints `SKILL <installs> <source>@<skill> <GitHub URL> [OWNER]`. A popular skill on another host is a `SKIP` line, because it can copy a known name. `--standards` takes a framework and searches `<framework> coding standards`, `<framework> best practices` and `<framework>`. It keeps a skill only if its name or owner has the framework name, so a popular skill of another subject drops out. It prints 3 `SKILL` lines. This is the only network call of the script. It asks for gzip, because a sandbox proxy can cut a long reply. A cut reply gets 3 tries, then a `Stop` message.

`steering.py index <folder> [--write]` makes `## How to Use` and `## Rules`. `steering.py rules <folder> --files … --topics …` prints the rules for a change, also for files that do not exist yet.

`steering.py lint` checks: `FRONTMATTER`, `SIZE`, `SECTION_MISSING`, `WHEN_LIST`, `INDEX_STALE`, `TOPIC_FORM`, `GLOB`, `GLOB_NO_MATCH`, `SECRET`, `RULE_FILE`, `RULE_TITLE`, `RULE_IMPACT`, `RULE_HEADING`, `RULE_WHY`, `RULE_BULLET`, `LONG_SENTENCE`, `RULE_PARAGRAPH`, `RULE_EXAMPLE`, `DOC_SOURCE`, `REFERENCE_LIST`, `REFERENCE_MISSING`.

- `DOC_SOURCE` reports a URL that is not https. It also reports a forum, a blog host, skills.sh or a link shortener.
- `REFERENCE_MISSING` reports a URL in a rule that `## Reference` does not list.
- With `--root`, the lint checks that each glob of `_topics.md` matches a file.

### Project overview

`/spec-steering readme` writes `README.md` from `templates/README.md`. It joins the three Kiro files `product.md`, `structure.md` and `tech.md`. A person reads the README first. An agent finds it through the line `Project overview: README.md` in `AGENTS.md`.

| Order | Section | Kiro source | Necessary |
|---|---|---|---|
| 1 | Title and one paragraph | product.md | Yes |
| 2 | Core concepts, Environments, Users and roles | product.md | No |
| 3 | Project structure, Key conventions | structure.md | Yes, Key conventions no |
| 4 | Tech stack | tech.md | Yes |
| 5 | Commands | tech.md | Yes |
| 6 | Configuration | tech.md | No |

- The order goes from the purpose to the code, then to the operation. Project structure comes before Tech stack, so that the tree gives the area names first.
- Key conventions hold rules about folders and layers. A rule about a library goes into `coding-standards`.
- The skill keeps each section that a person wrote. A section that is not in the template stays in its place.
- The overview goes stale when the code changes. The lint finds the stale parts.

`steering.py readme <README> [--root]` checks:

| Finding | Check |
|---|---|
| `README_SECTION` | The title, the paragraph and the necessary sections exist. The known sections are in the order of the template |
| `TREE_PATH` | Each path of the tree in Project structure exists. A path with `<`, `*` or `...` is a placeholder |
| `COMMAND_PATH` | Each `./` command and each script argument in Commands exists |
| `STACK_VERSION` | A version directly after a `STACK` name agrees with the exact version of `detect`. A range is no version |
| `POINTER` | `AGENTS.md` and `CLAUDE.md` link `README.md`. A `CLAUDE.md` that imports `@AGENTS.md` passes. With neither file, the finding names `AGENTS.md` |

`tests/readme/README.md` is the good example. The test copies it over `evals/fixtures/lending` and writes `AGENTS.md`. Then it lints with 0 findings.

## 11. Setup

| Harness | Setup writes | Model list |
|---|---|---|
| Claude Code | Nothing by default. On request: `.claude/agents/spec-*.md` | Aliases. Efforts from `claude --help` |
| Codex | `~/.codex/agents/spec-*.toml` | `codex debug models` |
| Copilot | `.github/agents/` or `~/.copilot/agents/`, with `model` and `reasoning-effort` | `copilot help config` |
| Devin | `.devin/agents/` or `~/.config/devin/agents/`, with the effort in the model ID | `devin models list` |

- Each file that setup writes has a marker and a hash. Setup changes a file only if the marker is there and the hash agrees. Else it shows the difference and asks.
- `spec_setup.py remove` deletes only files with a correct marker and hash.
- For Copilot, setup does not change `settings.json`. The frontmatter key is sufficient.
- For Codex, the phase files tell the main agent to pass `agent_type`. Without it, Codex starts a generic agent.
- Claude Code does not check the `effort` value, so setup checks it.

### The `verify-<app>` skill

`/spec-setup verify` creates it, and a normal setup offers it at its end. `verify.md` has the steps and the table of the tools.

- The skill is in the repository, because the start command, the seed data and the names of the elements belong to the app.
- The agent reads the repository first. It asks only for the tool, and for what the code does not show.
- A task of a new project uses the same steps. The user selected the tool before the design.
- The recommendation follows the surface and the repository. A tool of the harness, such as a simulator control, needs no install, but it works only in that harness.
- `spec-e2e` does the first run with a fresh context. This proves that a cold reader can use the skill, and that the subagent has the tool. A skill that never ran is a draft.
- `verify_lint.py` checks the name, the parts, the commands, the feature map, the links, the scripts, placeholders and a stop by process name.

### System design

`/spec-system` writes `docs/system/<name>.md` for the work of several specs. The table of the agreed decisions is at the start of this file.

- The three steps come before the document: load and limits, shape, technologies with cost. Each one ends with an answer of the user.
- The simplest shape is one app with one database. It is always an option, so each other part needs a number that asks for it. If a need with no number decides, such as a fair order, the skill asks the user first.
- After step 1, the document exists as a `Draft` with the part Load and Limits. In eval 43, the user said yes to a table that the chat never showed. A file is always visible, and the next session can continue from it.
- A fact that only the user knows is a question in the chat, with no recommended value and no ranges. In eval 43, the user accepted a guess of the agent. In the next run, the user selected a range, and the agent calculated with its highest value.
- Step 1 also asks what the first version must do. In eval 43, nobody asked how a buyer gets the ticket, so the design had no email service.
- After step 3, the skill looks at the reason for the shape again, because a technology can remove the number that decided it.
- The skill compares the time limits of each outside service with the times of the system. It also names the part that starts each timed job.
- If the numbers show one slow query or one missing index, the skill recommends one spec and stops.
- It reads the table of `tech-stack` only if that skill is installed. If not, it reads the official docs.
- `templates/system.md` has the parts. No script checks the document: the user reads and approves it.
- In the example, a real run proved the riskiest mechanism: 200 clients at one time on Postgres 18, and one got the seat. Its prices are from the AWS price list of 2026-12-29.

### Architecture decision records

`/spec-adr` writes one file for each significant decision. The principles come from [documentation-and-adrs](https://github.com/addyosmani/agent-skills/blob/main/skills/documentation-and-adrs/SKILL.md): record the reason, copy the convention of the repository, and replace an old record with a new one.

| Source | Gives the decision | Gives the reason |
|---|---|---|
| Spec | `spec.py decisions`: only an approved or a finished design | Alternatives Considered, Key Decisions |
| System design | The approved document of `docs/system/` | The chat of `spec-system`, then the user |
| Code | The code of today. It wins over each document | `git log -S`, comments, docs, then the user. Never a guess |

- The default folder is `docs/adr`, not `docs/decisions` of the source. `adr.py find` reports another folder or format that the repository uses, and that one wins.
- The record is compact: bold labels in place of headings, and 30 lines or fewer. In the first full run of eval 1, one record had 7 headings for about 8 lines of facts.
- It names no file of `.specs/` and no commit. Git can ignore `.specs/`, and a reader needs the fact, not the place. `**Links:**` has only pages of the web.
- If no source names a rejected option, the record says so: `**Rejected:** No alternative recorded: <reason>`. Without this line, an agent invents an option.
- `adr.py lint` checks: `NAME`, `NUMBER`, `LABEL`, `STATUS`, `SUPERSEDE` (both records name each other), `DATE`, `REJECTED`, `CONSEQUENCE`, `LINK`, `SPEC_FILE`, `PLACEHOLDER` and `LONG` (30 lines, and 3 sentences in Context and Decision).
- The lint cannot see if a decision is significant or if a reason is true. The user selects the decisions and reads the files.
- A choice that keeps the present code gets no record, with two exceptions: the user refused a real alternative, or it is the design approach. Without the record, the next spec asks again.

## 12. Context plan

| Rule | Limit |
|---|---|
| Router and one phase file | 3,500 tokens for each phase (characters divided by 4) |
| Subagent report | 150 tokens |
| `next` output | 200 tokens |
| Task extract | 1,500 tokens, read only by the implementer |
| Test output | Log file. The script prints the failed tests, 20 lines maximum |
| Main agent, up to the tasks gate | No target yet. The old 25,000 had a subagent as the writer. NOTES.md §9 has the new measurements |

Reasons:

1. The main agent holds the documents, 2,000 to 7,000 tokens for a full spec. It pays this for the shared understanding (§6). The explorers read the code and the web, so the main context holds only their notes.
2. The script returns the phase. The router needs no table of phases.
3. The script runs the verify commands. A subagent can report "complete" when no test ran (NOTES.md §4).
4. The exact test command is in the state and in each extract. Without it, each subagent guesses the command.
5. The gate prints the facts that the user approves: criteria count, shapes, seams, safety fact, waves. A count from the script is correct. A count from an agent can be wrong.

Each gate prints the artifact path, counts, and `/sdd:spec continue <name>`. The main agent asks the open decisions before the gate.

Start a new session for the code. The gate of the tasks recommends it, because the implementers and the reviews add much context. The files hold all that the next session needs, so a new session is possible at each gate.

## 13. Tests

1. Unit tests: one good and one bad case for each lint rule that stays (§9), plus tests for `spec.py`, `scan.py`, `spec_setup.py`, `verify_lint.py`, `adr.py` and `steering.py`.
2. `tests/specs/` must lint with no finding.
3. `tests/standards/coding-standards/` must lint with 0 errors and 0 warnings against `evals/fixtures/lending`.
4. `tests/adr/` must lint with 0 errors over `evals/fixtures/lending` with the spec `good-feature`.
5. `tests/system/` has the parts of the template of `spec-system`, and its total is the sum of its rows.
6. Before a release, `tests/sql_check.py` and `tests/stack_check.py` run the examples and check the tables.
7. Real sessions run from `evals/` only on request. A format check stops at the gate after `tasks.md`.
8. Codex, Devin and Copilot: install, setup, one subagent run, then removal of all added files.

[Taskfile.yml](Taskfile.yml) has the commands. [CLAUDE.md](.claude/CLAUDE.md) has the steps for a change of the format.

## 14. Limits of version 1

- The plugin makes no commit, and has no trigger and no CI. It writes to an issue tracker only after a yes (§5).
- `red` needs one failing test. It does not show that each new test fails.
- The user must select a strong model for the session, because it writes the documents and finds the cause of a bug (§6).
- `claude -p` refuses each write into `.claude/skills/`. An interactive session asks the user.
- The interview needs a live user.
- `spec-system` ran in ten real sessions (eval 43, `evals/README.md`, Iteration-9 to Iteration-17). The last one passed 31 of 31 checks, after three checks were corrected. The scores of the older runs are not comparable, because their checks had many conditions. No session started a spec from a system design.
- `spec-adr` ran in real sessions only in Claude Code, on small fixtures (evals 32 to 38). The other evals of the `spec` skill answer its question with no.
- The real sessions with `spec-e2e` ran only in Claude Code: a `PROVE` run for a web app, and evals 28 to 31 and the old evals 50 and 51 for a command line. No real session drove a mobile or a desktop app. In Codex, the `workspace-write` sandbox can block a browser or a simulator. The first run of `verify.md` shows this.

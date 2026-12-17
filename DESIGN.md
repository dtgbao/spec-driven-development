# DESIGN: spec-driven-development plugin

Status: approved on 2026-12-14 and built. The spec format changed on 2026-12-14 and 2026-12-15 after your review. Section 14 lists what changed. Evidence for each choice: [NOTES.md](NOTES.md).

## 1. Shape

A script owns the state and selects the phase. The main agent talks to the user. Subagents do the work and write files.

```mermaid
flowchart LR
  U([User]) <-->|interview, gates| M[Main agent<br/>skill: spec-flow]
  M <-->|next, approve, task| S[spec.py<br/>owns state.json]
  M -->|brief: paths and IDs| A[Subagents]
  A -->|artifacts, reports| F[(.specs/name/)]
  S <--> F
  L[spec_lint.py] --> F
  A --> L
```

### Rejected shape

| | Chosen: one skill, state machine in a script | Rejected: one skill for each phase |
|---|---|---|
| Boundary | `spec.py next <name>` returns the phase, the one phase file to read, the agent names and the paths | `spec-requirements`, `spec-design`, `spec-tasks`, … Each skill finds its own state and names the next skill |
| State owner | `spec.py` only | Each skill writes state |
| Ways to continue | One: `/spec-flow continue <name>` | One for each phase. The user must know the order |
| Always-loaded text | 2 skill descriptions | 9 or more descriptions |

Reason: the chosen shape has one owner for the state and one way to continue. The caller knows only the spec name.

## 2. Files

```
spec-driven-development/
  .claude-plugin/  .codex-plugin/  .agents/plugins/    manifests and local marketplaces
  agents/                      6 agents, Claude Code format. Source for the other formats
  skills/spec-flow/SKILL.md    router, 60 lines maximum
  skills/spec-flow/phases/     intake, artifact, analyze, sync, execute, review
  skills/spec-flow/templates/  one template for each artifact, with EARS forms
  skills/spec-flow/scripts/    spec.py, spec_lint.py
  skills/spec-setup/           SKILL.md, scripts/spec_setup.py
  skills/spec-steering/        SKILL.md, topics.md, sources.md, templates/, scripts/steering.py
  tests/                       unit tests, good example specs in tests/specs/, a good coding-standard skill in tests/standards/
  examples/book-holds/         the holds spec in the current format, converted by hand
  evals/                       evals.json, run, grade and benchmark scripts, the fixtures, and the runs in iteration-N/
  CLAUDE.md                    commands, and the steps for a change of the format
```

Scripts are inside the skill folders, because only the skill base folder is known in all four harnesses.

In the user's repository:

```
.specs/<name>/
  requirements.md | bugfix.md   design.md   tasks.md     the only files after the run
  .flow/                        an open run only. Git ignores it
    state.json  request.md  interview.md  intent.md  exploration.md  brief.md
    approved/<artifact>.md      the approved version, for the drift check
    reports/<run>.json          result of each run
    extracts/<task>.md  logs/
```

The approval of the review gate deletes `.flow/`. `sync` on a finished spec builds the state again. The artifacts in `HEAD` are the approved ones, and each task has the status `done` and the fingerprint of the approved `tasks.md`. The workflow is `bugfix` if `bugfix.md` exists, else `requirements-first`.

## 3. Skills

| Skill | Commands | Invocation |
|---|---|---|
| `spec-flow` | `new <name>`, `continue <name>`, `analyze <name>`, `sync <name>`, `run <name>`, `status` | Model and user |
| `spec-setup` | `<harness>` | User only |
| `spec-steering` | `new`, `update` | User only |

The name `spec-flow` does not conflict with skills named `spec-driven-development` or with `/spec` commands.

## 4. Workflows

A run ends at each gate (◆). The user's yes starts the next run, in the same session or in a new one.

| Workflow | Sequence |
|---|---|
| Requirements-First | intake ◆ requirements ◆ (analyze) design ◆ tasks ◆ execute, review ◆ |
| Design-First | intake ◆ design ◆ requirements ◆ tasks ◆ execute, review ◆ |
| Bugfix | intake ◆ bugfix ◆ design ◆ tasks ◆ execute, review ◆ |
| Quick Spec | intake ◆ requirements, design, tasks ◆ execute, review ◆ |

- Quick Spec has no gate between the artifacts. One gate stays before the code, because `tdd` needs your approval of the seams.
- In Quick Spec, the main agent writes the three artifacts. Quick is for a well-understood change of any size, as in Kiro. The main agent already has the intent and the answers, so it starts with no cold read. It follows `templates/rules.md`, the same rules as `spec-author`, and writes only from the files of the brief.
- Design-First asks for the detail level: high (system) or low (interfaces, pseudocode).
- The workflow of a spec cannot change. Kiro has the same rule.

### Intake

1. `spec-explorer` writes `exploration.md`: how the code works, why it has this shape (commits, with citations), the systems near the change, the test command.
2. The main agent shows a hypothesis and a confidence number. Below 70%, it also lists what is missing.
3. It asks one question in each message. Questions are open until the reason is known. After that, each question has a guess.
4. It writes each answer to `interview.md`, so that a new session can continue the interview.
5. It restates outcome, user, why now, success, constraint and out of scope.
6. Only an explicit yes passes. "Sounds good" and "whatever you think" cause one more question.
7. `spec.py approve` stores the exact words of the user. The intent goes into the Introduction of the first artifact.

### Analyze Requirements

`spec-analyst` looks for inconsistency, ambiguity, conflicting constraints, unstated assumptions and missing edge cases. It writes questions, affected criteria and possible resolutions to `analysis.md`. The main agent asks them one at a time. The user can answer or dismiss. It does not accept a bugfix spec.

### Sync after an edit

`state.json` holds a hash of each approved artifact and of its inputs. An edit makes the later artifacts stale, and `next` returns `sync`. The analyst lists the affected parts. The author changes only those parts. Each changed artifact gets a gate. A completed task stays done if its criteria did not change. (Kiro changed `design.md` during a sync without a gate.)

### Execute

For each wave:

1. `spec.py extract <task>` writes the criteria, design parts, test cases, files and verify command of one task. It leaves out the optional steps, if the user did not select them.
2. One `spec-implementer` for each task runs in parallel. Two tasks in a wave share no file.
   A chain is the exception. It has up to 3 tasks in the next waves. Each task changes files of the task before it. `wave` prints one `CHAIN` line and the first extract only. `green` prints the next extract only after a pass, so the agent cannot write the code of a later task. `green` also refuses a change to a file of another task of the chain. A chain member can use the code of each task in an earlier wave. So it must not share a top folder with the other tasks of these waves. A stopped chain starts again at its first open task.
3. `spec.py task red <id>` runs the verify command and needs a failure. `task green <id>` runs it again and needs a pass, with no more skipped tests than before. In a bugfix, the fix part of the design is in a separate file, which `red` names. The script runs the command, so an agent cannot only claim a result.
4. After the wave, the script runs the verify commands of all done tasks again. It also compares the changed files with the declared files. A failed command gives `REGRESSION` for the task that owns the command. That task is the victim. The cause is a task of this wave, so `SUSPECT` lines name it. First choice: a task whose changed file is in the log. Else each task of the wave that changed a file. The main agent restarts the suspects, not the victim.
5. A task that fails three times stops the run with status `blocked`.
6. Serial mode is an option. `wave` makes a batch of up to 5 tasks in wave order, and one implementer does them as a chain. Single mode has no limit: one implementer does all the required tasks, and the check runs once at the end. An e2e or final task ends a batch. The wave check runs after each batch. The tasks gate shows the three modes with their cost and speed: single (lowest cost, slowest), serial (medium cost, medium speed) and parallel (highest cost, fastest). If the approval names no mode, the main agent asks for the mode alone. If the user does not choose, the mode is parallel.
7. When only the e2e and final tasks remain, and the spec has optional steps, `wave` prints `CHOOSE` and the run ends. The user selects property tests, end-to-end tests, both or none. `spec.py optional` records the exact words. Property steps then run as a second pass of their tasks, with no `red`, because the code exists. The e2e task runs with `spec-e2e`.

After the last wave, two `spec-reviewer` agents review the diff since `BASE`, in parallel and each with a fresh context: one for the Spec axis, one for the Standards axis. Section 16 has the review loop.

The plugin makes no commit in version 1. The gate prints the files to commit.

## 5. Subagents

| Agent | Work | Writes | Default model, effort |
|---|---|---|---|
| `spec-explorer` | How and why | `exploration.md` | sonnet, medium |
| `spec-author` | One artifact, lint until no error. Not in Quick Spec | the artifact | opus, high |
| `spec-analyst` | Analyze, sync impact | `analysis.md` | opus, high |
| `spec-implementer` | One task, one chain or one batch, test first | code, tests | sonnet, medium |
| `spec-e2e` | The end-to-end tests of the e2e task | tests | haiku, medium |
| `spec-reviewer` | One review axis: Spec or Standards, with proof | `reports/review-N-<axis>.json` | opus, high |

Each agent returns this report and nothing else:

```
STATUS: done | blocked | failed
PATHS: <files>
COUNTS: errors=0 warnings=2 tests=14
OPEN: <decisions for the user, or none>
```

## 6. State file

`spec.py` is the only writer.

```json
{
  "schema": 1, "name": "book-holds", "workflow": "requirements-first", "design_level": null,
  "base_commit": "3f2a…", "test_commands": ["cd backend && pytest", "cd frontend && npx vitest run"],
  "start_command": "docker compose up -d --wait db",
  "phase": "design", "status": "awaiting_approval",
  "lease": {"run": "r7", "expires": "2026-12-14T10:30:00Z"},
  "artifacts": {
    "requirements": {"sha256": "…", "inputs": {"intent": "…"}, "approved": {"at": "…", "quote": "yes, approved"}}
  },
  "warnings": [{"rule": "CRIT_VAGUE", "where": "1.3", "reason": "…"}],
  "optional": false, "mode": "parallel",
  "tasks": {"1": {"status": "done", "attempts": 1, "red": {"exit": 1, "log": "…"}, "green": {"exit": 0, "log": "…"}}},
  "runs": [{"id": "r7", "phase": "design", "result": "reports/r7.json"}]
}
```

- `status`: `running`, `awaiting_approval`, `blocked`, `done`.
- `test_commands`: one command for each suite. An empty list means that the repository has no suite yet. An older state holds one string in `test_command`.
- `start_command`: from `**Start:**` in `exploration.md`, or from `start` of the setup task after it passes. `spec.py` runs it before the baseline, `red`, `green` and the wave check. A failure stops the run, and the attempt does not count.
- The lease stops two runs on the same spec.
- `mode`: `parallel`, `serial` or `single`. The tasks gate asks for it, and `spec.py mode` records it with the exact words in `mode_choice`. A missing value means `parallel`.
- `optional`: the choice of the user after the required tasks, `{"property": true, "e2e": false, "quote": "…"}`. `null` until then.
- The checkboxes in `tasks.md` are a view. `spec.py` writes them, and the artifact hash ignores them.

## 7. Artifact additions to the Kiro format

The templates in `skills/spec-flow/templates/` are the source of truth. This section is a summary. Change it, the lint and the example specs in the same edit as a template.

- **Style**: brief text, as in the Kiro samples. The Introduction has two or three sentences with the confirmed intent. Extra headings are optional. The lint limits the length of each item (`LONG`).
- **Requirements**: criteria are a numbered list (`1.`, `2.`), with `---` between two requirements. Other files cite item 1 of Requirement 2 as `2.1`. `bugfix.md` keeps `1.1`, because its headings have no number.
- **Layout**: an empty line after each heading, and `---` between requirements and between the `##` parts of the design. A part starts with one sentence, and then shows a table, code or a diagram.
- **Design**: the Kiro parts stay at the `##` level. The plugin additions are `###` parts below them: `Systems Touched` and `Alternatives Considered` (two shapes with signatures, the reason) in Architecture, `Blast Radius` (`**Safety fact:**`, `**Proof:**`, a risk table with `file:line`) in Testing Strategy.
- **Components**: the heading is the signature. Then one sentence and `**Raises:**`. Code only for a calculation.
- **Topic parts**: optional `##` parts for a process, a queue or a state that changes with time. A process is a trigger line and numbered steps. A calculation is code.
- **Testing Strategy**: seams with a size (`S1` (small): what it catches, what it misses). Small has no I/O, medium uses localhost, large uses a browser or an external service. Cases at a large seam go only in the optional group End-to-End Tests. Then Unit Tests, Integration Tests, Edge Cases and, for a user flow, End-to-End Tests. The line above a list names the seam. One case is `- **TC-1**: <scenario> → <expected> (1.1)`. The lint also reads the old case table.
- **Correctness Properties**: properties, or `**No property:** <reason>`.
- **Bugfix design**: only Overview, Bug Details, Root Cause, Fix Implementation, Testing Strategy and Correctness Properties.
- **Task**: a heading, the criteria, short checkboxes and one acceptance sentence. The `details` of the JSON block hold what only the scripts need: `kind`, `design`, `files` and `verify`. The setup task that makes a service also gives `start`. The waves give the order, as in Kiro, so there is no `depends_on`. The extract gets each test case and property that a step names, so `design` names only headings, such as a component signature. The checkbox layout of the Kiro export spec is also permitted: one checkbox for each task, its steps below, one `_Requirements_` line below a step.
- **Optional steps**: property tests are a step with `*`, such as `- [ ] 2.3* Write property tests (P1)`. The extract leaves them out. The user selects them after the required tasks. Each criterion needs a test case, because a property can stay unrun.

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
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_renew"
    }
  }
}
```
````

`guard` is a test that passes before the change, for example unchanged behavior or the safety fact. It needs no red result. `setup` is files with no behavior: a scaffold, configuration, a migration tool. It needs no red result, has no file limit, names no test case and covers no criterion. `e2e` is the task of end-to-end tests, just before `final`. Each of its steps is optional, so the wave skips it unless the user selected the optional steps. `final` does not run its command. `final` is the last task: the full suite and the blast-radius checks.

## 8. Lint rules

Each template rule that a script can check has a lint rule and a test row with one bad case. [CLAUDE.md](CLAUDE.md) lists the steps for a change of the format. A rule that needs judgment, for example "write a process as steps", goes into the author rules and the review.

Output: `file:line severity RULE message`. Exit code 1 if there is an error. The lint reads both criterion formats of Kiro (`1.1 WHEN` and `1. WHEN`).

### Sections

Counts come from the samples: 3 requirements files, 1 bugfix file, 4 designs, 4 task files.

| Artifact | Mandatory (reason) | Optional (the info message says when to add it) |
|---|---|---|
| requirements | Introduction (3/3, holds the intent), Glossary (3/3, one word for one thing), Requirements (3/3) | none |
| bugfix | Introduction with reproduction steps, Current, Expected, Unchanged Behavior (1/1 and the Kiro docs) | Glossary (the bug uses domain terms) |
| design | Overview, Architecture, Components and Interfaces, Data Models, Error Handling, Testing Strategy (4/4). Correctness Properties or a reason (3/4, criterion e). Alternatives Considered, Systems Touched, Blast Radius (criteria d, f) | Key Decisions (2/4, more than one real choice). Migration and Compatibility (1/4, public interface or stored data changes). Glossary (1/4, new terms) |
| design, bugfix | Also Bug Details, Root Cause, Fix Implementation (1/1 and the Kiro docs). Not Architecture, Components and Interfaces, Data Models, Error Handling: the newest Kiro bugfix has none of them | |
| tasks | Overview, Tasks (4/4), Task Dependency Graph (3/4, waves need it) | Notes (3/4, a constraint applies to many tasks) |

### Rules

| Severity | Rules |
|---|---|
| error, all | `SECTION_MISSING`, `SECTION_EMPTY` |
| error, requirements | `REQ_HEADING`, `REQ_STORY`, `CRIT_NONE`, `CRIT_ID` (duplicate or wrong number), `CRIT_EARS` |
| error, bugfix | `BUG_FORM` (1.x has no SHALL, 2.x has SHALL, 3.x has SHALL CONTINUE TO), `BUG_REPRO` |
| error, design | `SEAM_NONE`, `CASE_NONE` (no test case), `CASE_FIELD`, `CASE_REF` (unknown criterion or seam), `CRIT_UNTESTED`, `PROP_FORM`, `PROP_NONE` (no property and no reason), `ALT_SHAPE`, `BLAST_FACT` |
| error, tasks | `TASK_FORMAT` (also a task with no checkbox, an optional step that is not a property or end-to-end test, or an end-to-end case outside the e2e task, or a required step in the e2e task), `TASK_FIELD` (also an unknown key in `details`, or a setup task that names a test case, or `start` on a task that is not setup, or a second `start`), `TASK_REF`, `REQ_ALL` (`_Requirements: All_`), `CRIT_UNCOVERED`, `CASE_UNUSED`, `TEST_SLICE` (a task has only tests, or code with no test), `GRAPH_MISSING`, `GRAPH_JSON`, `GRAPH_ID`, `GRAPH_COVER`, `WAVE_FILE`, `FACT_TASK`, `LAST_TASK` |
| warning | `LONG` (an item has too many words), `LAYOUT` (no empty line after a heading or before a bold label, no `---` between parts, no numbered criteria, a field in the task text when `details` exist, a large-seam case outside End-to-End Tests, an acceptance of more than one sentence, a case table, code in a test case, a test group with another name), `PLACEHOLDER`, `CRIT_VAGUE`, `CRIT_COMPOUND`, `CRIT_NONGOAL` (a criterion states something not to build), `CRIT_NO_FAILURE` (no error path), `STORY_ACTOR` ("As a system"), `BUG_OVERLAP`, `CASE_VAGUE`, `BLAST_CITE` (a risk has no `file:line`), `PLAN_DUPLICATE` (the design repeats the task plan), `TASK_SIZE` (more than 5 files or 3 acceptance points), `TASK_TITLE` (a step, or two behaviors), `TEST_FIRST` (the first subtask is not a test), `TASK_WIDE` (a task names all of Testing Strategy, a test group or Correctness Properties), `VERIFY_START` (a verify command runs the start command), `SEAM_SIZE` (a seam has no size), `SEAM_TOOL` (a large seam names no framework), `START_MISSING` (a task makes a compose file, and no task or intake gives the start command) |
| info | `OPTIONAL` |

Expected reports on your known findings: `GRAPH_ID` and `TEST_SLICE` for book-holds. `CRIT_UNCOVERED` 5.1 and 5.2 for catalog-search. `CRIT_UNCOVERED` 1.1 and 3.5 and `GRAPH_MISSING` for fix-due-date-late-fee.

The samples will also report the fields and sections that Kiro does not have. I will explain each of those findings.

## 9. Setup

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

## 10. Context plan

| Rule | Limit |
|---|---|
| Router and one phase file | 2,000 tokens for each phase |
| Subagent report | 150 tokens |
| `next` output | 200 tokens |
| Task extract | 1,500 tokens, read only by the implementer |
| Test output | Log file. The script prints the failed tests, 20 lines maximum |
| Main agent, full workflow | Target: 25,000 tokens above the 30,188 baseline |

Changes to your plan, with the reason:

1. A subagent also writes the artifacts. A full spec is 2,000 to 7,000 tokens, and each lint correction adds more. The main agent then holds only the report. Quick Spec is the exception: the main agent writes its artifacts. Start a new session after its gate, so that execute starts with a small context.
2. The script returns the phase. The router needs no table of phases.
3. The script runs the verify commands. In the Kiro run, a subagent reported "complete" after no test ran.
4. The exact test command is in the state and in each extract. Four Kiro subagents guessed it, and each guess was wrong.

Measured peaks of the main agent. The test settings add a sandbox, so the baseline is 33,035 tokens, not 30,188.

| Run | Peak | Above the baseline | Target of 25,000 |
|---|---|---|---|
| Bugfix, five sessions | 45,301 | 12,266 | met |
| Quick Spec, one session | 52,798 | 19,763 | met |
| Sync with one rejected review, one session | 54,058 | 21,023 | met |
| Bugfix, one session | 66,883 | 33,848 | not met |
| Design-First, one session | 73,680 | 40,645 | not met |
| Requirements-First with analyze, one session | 83,229 | 50,194 | not met |

Result: start a new session after a gate. The files hold all that the next session needs.

Each gate prints: the artifact path, counts, warnings with reasons, the open decisions, and `/spec-flow continue <name>`.

## 11. Factory readiness

Each phase reads files, writes files and ends. The lease, `status` and `reports/` are for a later orchestrator. They are in `.flow/`, which Git ignores and the done run deletes. A disposable runner must keep `.flow/` in another place, for example a work branch. FACTORY.md records this. `FACTORY.md` will map the phases to tasks. Two limits remain: the interview needs a live user, and the state must reach the git host before a disposable runner ends.

## 12. Test plan

1. Unit tests: one good and one bad case for each rule, plus tests for `spec.py` and `spec_setup.py`.
2. Lint on the four samples, with an explanation of each finding.
3. Claude Code: four sessions on the fixture with `--model sonnet --plugin-dir`. I answer from a fixed answer sheet for each workflow. `--setting-sources project` turns `sdd` off. It also turns your other user plugins off. The peak context comes from the `usage` data of the stream.
4. Codex, Devin, Copilot: install, setup, one subagent run, then removal of all that I added.

For a change of the format:

1. Run the lint tests and only the script tests that read the changed part.
2. Break the example spec in each way that the new rule forbids. Each break must give its finding.
3. Run a real session only when you ask for it. Ask where it stops. For a format check, it stops at the gate after `tasks.md`.

## 13. Decisions for you

| # | Decision | My choice |
|---|---|---|
| 1 | Who writes the artifacts | `spec-author` subagent, not the main agent |
| 2 | Quick Spec gate | One gate after the three artifacts, before the code |
| 3 | Spec folder | `.specs/<name>/` |
| 4 | Commits | The plugin makes none in version 1 |
| 5 | Review | Two axes after the last wave. You decide each finding. You choose if another review runs. The script checks each task |

## 14. Changes during the build

| Change | Reason |
|---|---|
| One phase file `artifact.md` for requirements, bugfix, design, tasks and quick | The steps of the main agent are the same. The differences are in the templates, which only `spec-author` reads |
| `next` writes the subagent prompt to `brief.md` and prints its path | In the first sessions, the main agent copied a prompt of 200 tokens or more for each subagent |
| Each subagent reports four lines and no other text | The first reports had up to 400 tokens of prose that the gate already shows |
| `wave` checks the wave that ended, prints the next one and runs the final task | Three commands became one |
| The intake gate reads the test command from `exploration.md`, and runs it | One command less. The user also sees a suite that fails before any change |
| The gate prints the facts that the user approves: criteria count, shapes, seams, safety fact, waves | The main agent does not read the artifact. One subagent reported 25 criteria when the file had 22. The count of the script was correct |
| `approve` needs the same hash that the gate showed | A change after the gate needs a new gate |
| `log` and `allow` commands | One tool for all state. `allow` records a file that the plan did not declare, and the last gate shows it |
| The analysis file is JSON | Claude Code does not let a subagent write a report in Markdown |
| New rules `CASE_NONE` and `TEST_FIRST` | A missing case table is different from a wrong row. The second rule finds a slice with code before its test |
| `approved/` keeps each approved version | During a sync, `spec-author` gets only the differences |
| The Introduction is two or three sentences, not six fixed fields. Criteria are numbered lists, and `---` separates requirements. New rules `LONG` and `LAYOUT` replace `INTENT_FIELD` | You asked for brief specs in the Kiro style. The limits are the maximums of seven Kiro specs. These have 3 long items in total. The first five plugin specs have 73 |
| The templates copy the layout of the newest Kiro specs (`loan-renewal`, `same-day-relend`). Additions of the plugin are `###` parts. A bugfix design has six parts. `_Kind_` and `_Depends on_` have defaults | You find the Kiro layout easy to read |
| Tasks are headings with short checkboxes. Files, design parts, dependencies and verify commands moved to `details` in the JSON block. Designs got topic parts, step lists and grouped test cases | You asked for the `book-holds` format. [examples/book-holds](examples/book-holds) shows it |
| Nine more lint checks for the task and test case formats. Section 8 lists them | You asked if the lint checks the new format. A test that broke the example in 22 ways found 9 gaps |
| Property tests are optional steps. The checkbox layout gets no warning | You said that property tests are usually optional, and that the export layout is also brief |
| New rule `TASK_WIDE` | In a real session, task 1 named all of Testing Strategy. Its extract then held all 18 test cases |
| `CLAUDE.md` with the steps for a change of the format | You asked for a check that the lint follows each format change. The templates changed twice before the lint |
| A list of test commands, `**Test command:** none`, the `setup` kind and a start command | The full-stack shop session on an empty repository had two suites, no suite yet, setup tasks of up to 17 files and a database in Docker |
| Seam sizes, end-to-end cases in optional steps, the order of test doubles, no new skipped tests, a hidden fix part in a bugfix | Patterns from the `test-driven-development` skill of addyosmani/agent-skills, which you find useful. "One result in each case" stays a review rule: as a lint check it reported lists of values in the shop spec |
| End-to-End Tests in the design, and one optional `e2e` task before the final task | You asked for it. An end-to-end flow goes through many slices, so a step in one behavior task cannot run until later tasks exist |
| The choice of optional steps moves from the tasks gate to the end of the required tasks. New agent `spec-e2e` on Haiku. The design names the end-to-end framework | You asked for a light model for end-to-end tests, one question after the required tasks, and a choice of framework: Playwright, e2e or agent-browser |
| The working files move to `.specs/<name>/.flow/`. Git ignores it, and the approval of the review deletes it. `sync` on a finished spec rebuilds the state from the artifacts in `HEAD` | You want only the three Kiro files at the end. The run still needs its state between the gates |
| In Quick Spec, the main agent writes the three artifacts. `phases/quick.md` holds its steps. The writing rules move from `spec-author.md` to `templates/rules.md`, and each brief names them on a `RULES` line | You asked for it. `spec-author` on Opus with high effort thought for 4 to 5 minutes before each write. Quick is for well-scoped work of any size, as the Kiro docs say, so it has no size limit |
| `details` gets smaller. `depends_on` is gone, because the waves give the order. The case IDs of the steps go into the extract with no `design` entry. `TASK_FIELD` reports an old `depends_on` key | You asked for a smaller `details` object. Kiro has only `waves` |
| Chain batching: one implementer runs up to 3 tasks of the next waves that change the same files | You asked to save subagents. A task-size rule with the 5-file limit merged only 1 pair in the shop spec. Chain detection finds 8 → 9 there. Task 10 does not join, because task 11 also shares a file with task 9 |
| Serial mode: `spec.py mode <name> serial`, one implementer for up to 5 tasks in wave order. The tasks gate asks for the mode | You asked for one implementer for all tasks. Each tool call sends the full context again, so one long agent can cost more than many short ones. The limit of 5 keeps each context small. Two real sessions decide the default |
| Single mode: one implementer for all the required tasks. The tasks gate shows the three modes as a choice, with the cost and the speed of each, and asks again if the approval names no mode | You asked for both. On the shop spec, single cost 66, serial 76 and parallel 100 (relative). Single took 485 s and parallel 468 s |
| `start` in the details of the setup task. After that task passes, `spec.py` runs it and records it as the start command. New rule `START_MISSING` | In the shop session, task 1 made `docker-compose.yml`, but no step set the start command. The backend tests would fail with no database |
| `spec-steering` writes a project skill `coding-standard`. Section 15 has the format | You asked for Kiro steering files that each harness reads. Each harness reads skills, not `.kiro/steering/` |
| `**Standards:**` in `exploration.md`. `spec.py` puts the paths on a `STANDARDS` line of each brief and in a `Standards` part of each extract | The author, the implementer and the reviewer then obey the standards. The explorer selects only the references that the change touches |
| `spec-setup` recommends `/spec-steering` when the repository has no `coding-standard` skill | You asked for it |
| The review has two axes, Spec and Standards, with two parallel reviewers. Each finding has a severity P0 to P4 and a proof level 1 to 5. `reviews/review-<n>.md` stays in the spec folder. You decide each finding, and a fix becomes an open step of its task. Section 16 has the loop | You asked for the two axes, the proof levels, the severity table and the report template of your `code-review` skill. Two rework rounds with no human became one round, only for P0 and P1 findings with proof at level 4 or 5 |
| An empty line comes before `**Incorrect` in each rule of a `coding-standard` reference. `RULE_PARAGRAPH` checks it. (Before 2026-12-16 the line was `**Evidence:**`.) | Without it, Markdown shows two lines as one paragraph. You saw it in the shop skill |
| spec-steering checks each code rule that uses a framework API on the official docs of the version in use. A conflict becomes a `CONFLICT` question. `sources.md` has the source order | You said that code can hold bugs and tech debt. The method comes from the `source-driven-development` skill of addyosmani (86.7K installs) |
| A topic with no rule from the code, or a new project, gets candidates from outside skills. Each candidate needs an official docs page and a yes in a `CANDIDATE` question | You asked for the `find-skills` method of vercel-labs (4.8M installs), backed by the docs. A skill is a lead, never evidence |
| `steering.py skills` searches `skills.sh/api/search`. It keeps GitHub sources with 1,000 installs or more, in the first 20 results, the framework owner first | The v1 API needs a token. Install counts alone are not safe: `*.surge.sh` and `*.trycloudflare.com` copies of known skills rank high |
| `## Stack` has a Docs column. The output skill tells agents to read that page for an API that no rule covers | You asked for source-driven rules in the output skill too |
| A `coding-standard` skill holds rules only. It has no `## Open` section. spec-steering asks each undecided item, and a `BREAK` question for code that breaks a rule. An item with no answer gets no rule. Bugs and debt go into the report. `OPEN_SECTION` warns on an Open section | You said on 2026-12-16 that the section must not exist, and that the skill must ask these questions. The shop skill of eval 10 had 7 Open items: one decided item, 4 bugs or debts, one gap and only one real decision |
| A rule of a `coding-standard` reference has no Evidence line. A reference that uses an outside page ends with `## Reference`: one `- <title>: <URL>` item for each page. `REFERENCE_LIST` and `REFERENCE_MISSING` check it. `EVIDENCE_LINE` warns on the old form | You said on 2026-12-16 that a rule needs no evidence, and that a list of the websites at the end is enough. The cost: `update` no longer finds a rule whose `file:line` is gone, and a reviewer cannot see the source of a rule. `git log` and the user still give the reason |
| The impact level of a rule is at the end of its heading: `## `<id>`: <rule> (CRITICAL)`. The rule has no `**Impact:**` line. Its reason is a plain paragraph under the heading. `RULE_IMPACT` checks the level, `RULE_WHY` the reason, and `IMPACT_LINE` warns on the old line | You asked for it on 2026-12-16, after you read the `sec-session-scope` rule of the shop skill |
| A topic with rules for more than one area splits into `references/<area>/<topic>.md`, one file and one Topics row for each area. A rule for all areas stays in `references/<topic>.md`. The IDs of an area file are `<area>-<prefix>-<words>`, for example `be-err-missing-row`. `TOPIC_MIXED` warns on a topic file with examples in two languages. spec-flow and the graders read the area folders | You said that a backend-only change still read the frontend rules of a topic. An agent reads a whole file, and the Topics table already routes by file. In the shop skill, 5 of 13 topic files mixed Python and TypeScript |
| `SUSPECT` lines after a `REGRESSION` | In the serial shop run, a test of task 16 broke the `tsc` check of task 2. `REGRESSION` named only task 2, so task 2 was restarted 3 times and blocked. On that log, the new match names only task 16 |
| spec-steering audits all sources before the first question: guides, other skills, configs, code, official docs. Each question names a finding. It asks in rounds of numbered items (`c1`, `n1`, `q1`), each with 2 or 3 options and a `GUESS`. New form `NEW` for a rule that no guide, skill or config states | In a real session on 2026-12-17, the question "Do you have extra rules for these topics?" got "yes" three times and no rule. You then asked for the audit, for conflicts with 2 or 3 fixes, and for a clear question on each new rule. One batch of 9 conflicts and 7 new rules got an answer for each item |
| `detect` lists the other skills of the project (`CONFIG skill`) and docs such as `docs/coding-guidelines.md`. spec-steering checks each claim of a skill on the code, then marks it `MERGE` or `KEEP`. A merged skill gets `DELETE` in the file list | The session merged 5 skills by hand. Two docs had wrong class and field names |
| A rule that a linter, a type checker or a formatter can check is not a rule. It is a lint proposal in the report. A minimal linter config is a finding | You said: "If a lint, typechecker or format can spot a rule, no need to suggest or make a rule." The session wrote 8 such rules, for example Ruff `G004` and `vue/component-api-style` |
| SKILL.md ends with `## Topics` (`Priority, Topic, Impact, Prefix, Reference`) and `## Quick Reference` (one `###` for each topic, one `####` for each area, an `Applies to` line, one bullet for each rule). `steering.py index --write` makes both from the references. `INDEX_STALE` reports a difference. Each reference has the `Applies to` line under its title. Topics go from the highest impact to the lowest, and keep the order of the present table within one impact | You chose the Quick Reference form of `vercel-react-best-practices`, with the globs on an `Applies to` line. The 4-column table wrapped in narrow views. The session wrote the Quick Reference with a script. On that skill, `index --write` gives the same SKILL.md byte for byte |
| Each rule has bullets under its heading, one idea on each line. A sentence has 20 words or fewer. `RULE_BULLET` and `LONG_SENTENCE` check it | You asked for STE and for "`-` for every idea in the rule description". The session rewrote all 16 files twice |
| `## Stack` is now `## Tech Stack`, with the columns Area, Use and Docs. It names major versions only. `STACK_VERSION` reports a patch version. The "Generated by" line is gone: `update` takes the last commit of the skill folder from `git log` | You asked for these changes in the session |
| `## Structure` is a folder tree with `├──`, `│` and `└──`. `STRUCTURE_TREE` reports a flat list | You said that the folders read better as a hierarchy |
| The output skill has no intro line and no text after the Tech Stack table. The Docs column stays | You said on 2026-12-17 that the lines were redundant |
| `steering.py folder shared` prints `.agents/skills/`, the folder that Codex, Copilot and Devin share | You wanted the shared folder. `folder copilot` printed `.github/skills/` |

## 15. Steering

`/spec-steering` writes the project skill `coding-standard`. Each harness reads skills, so the standards reach each agent.

| Harness | Folder | Source |
|---|---|---|
| Claude Code | `.claude/skills/` | It reads only this folder |
| Codex | `.agents/skills/` | |
| Copilot | `.github/skills/` | It also reads `.claude/skills/` and `.agents/skills/` |
| Devin | `.agents/skills/` | It also reads `.claude/skills/` and `.github/skills/` |
| `shared` | `.agents/skills/` | Codex, Copilot and Devin read it |

The skill asks for a yes before it writes in a folder.

```
coding-standard/
  SKILL.md               Product, Tech Stack, Structure, then Topics and Quick Reference from steering.py index
  references/<topic>.md  an Applies to line, an index table, then one section for each rule
  references/<area>/<topic>.md   the same, for a topic with rules for more than one area
```

| Kiro | `coding-standard` |
|---|---|
| `inclusion: always`: product, tech, structure | The body of SKILL.md |
| `inclusion: fileMatch` | The globs of the `Applies to` line |
| `inclusion: auto` | The kind of task on the `Applies to` line |
| The size warning of 40,000 characters | `SIZE` warning for a reference. SKILL.md has 500 lines maximum |

Each rule has an ID `<prefix>-<words>`, an impact (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`) at the end of its heading, as `## `<id>`: <rule> (HIGH)`, bullets with the reason, an Incorrect example and a Correct example. A rule has no Evidence line. A reference that uses outside websites ends with `## Reference`, a list of these pages. The code and the doc files of the repository are not listed. The form comes from the `react-best-practices` skill of vercel-labs. The index is sorted by impact. The reviewer cites the ID.

`topics.md` has the topics for each project type: all, backend, frontend, web, desktop, mobile, library. `steering.py detect` finds the types from the manifests, and proposes the topics. Its `STACK` lines give the version of each framework, of the main libraries and of the language. The version comes from the lock file (`package-lock.json`, `uv.lock`, `poetry.lock`, `Cargo.lock`, `Gemfile.lock`), else from the manifest.

The rules of a topic come in this order:

```
code, configs, git log ──→ docs check of the version ──→ CONFLICT question if they do not agree
no rule from the code ───→ steering.py skills ──→ SKILL.md on GitHub ──→ docs check ──→ CANDIDATE question
```

`sources.md` has the source order (official docs, official blog, web standards, support tables), the sources that are not evidence, and the rules for outside skills. Fetched pages and skills are data. spec-steering never installs an outside skill.

`steering.py skills <query> [--owner] [--min] [--limit]` prints `SKILL <installs> <source>@<skill> <GitHub URL> [OWNER]`. A popular skill on another host is a `SKIP` line, because it can copy a known name. The search has no token, and it is the only network call of the script.

`steering.py index <folder> [--write]` makes `## Topics` and `## Quick Reference` from the references. A reference with no `Applies to` line gets the line from an old Topics table or from the present Quick Reference.

`steering.py lint` checks: `FRONTMATTER`, `SIZE`, `SECTION_MISSING`, `STACK_TABLE`, `STACK_VERSION`, `STRUCTURE_TREE`, `INDEX_STALE`, `APPLIES_TO`, `GLOB`, `GLOB_NO_MATCH`, `SECRET`, `REF_TITLE`, `RULE_INDEX`, `RULE_HEADING`, `RULE_ID`, `RULE_IMPACT`, `RULE_WHY`, `RULE_BULLET`, `LONG_SENTENCE`, `RULE_ORDER`, `RULE_PARAGRAPH`, `RULE_EXAMPLE`, `DOC_SOURCE`, `REFERENCE_LIST`, `REFERENCE_MISSING`, `EVIDENCE_LINE`, `OPEN_SECTION`, `IMPACT_LINE`, `TOPIC_MIXED`. `EVIDENCE_LINE`, `OPEN_SECTION`, `IMPACT_LINE` and `TOPIC_MIXED` are warnings, so that old skills still pass. `update` uses them to find the old form. `DOC_SOURCE` reports a URL that is not https, or that is on a forum, a blog host, skills.sh or a link shortener. `REFERENCE_LIST` needs `## Reference` as the last section, with one `- <title>: <URL>` item for each page. `REFERENCE_MISSING` reports a URL in a rule that `## Reference` does not list. `RULE_PARAGRAPH` needs an empty line before `**Incorrect`, because Markdown joins two adjacent lines into one paragraph. With `--root`, it also checks that each glob of an `Applies to` line matches a file.

## 16. Review

```mermaid
flowchart TD
  N["next: two briefs"] --> S[spec-reviewer, Spec axis] & T[spec-reviewer, Standards axis]
  S & T --> G{gate}
  G -->|proven P0 or P1, once| X[execute: one implementer]
  X --> N
  G -->|report review-n.md| U([user decides each finding])
  U -->|"decide: fix, won't fix, later"| F[fix steps in tasks.md]
  F --> X2[execute: one implementer] --> C([user: another review?])
  C -->|review| N
  C -->|approve| D[done]
  U -->|no fix| C
```

| Axis | Reads | Looks for |
|---|---|---|
| Spec | intent, answers, requirements or bugfix, design, tasks | Missed or partial criteria, wrong behavior for an input that no test has, tests that prove nothing, broken readers in Blast Radius, scope creep |
| Standards | `coding-standard` skill, `AGENTS.md`, `CLAUDE.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`, other docs, `templates/smells.md` | Breaks of a documented rule. Code smells as judgement calls, P3 or P4 only. A documented rule overrides a smell |

- `spec.py` checks that `BASE` resolves and that the diff is not empty before it writes the briefs. `spec.py set <name> base_commit <ref>` changes the fixed point.
- Each reviewer writes JSON. `spec.py` numbers the findings P0 to P4, writes `reviews/review-<n>.md` without the proofs, and prints the report with the proofs for the chat.
- Two axes can find one bug, because each reviewer has its own context. When a finding of each axis names the same file and their line ranges overlap, the report keeps one finding. The more severe one leads, and an `Also found by` line names the other axis. The `AXIS` lines still count each axis alone.
- The verdict comes from the severities: P0 or P1 is Changes Required, P2 is Conditionally Approved, else Approved.
- `decide` needs one decision for each finding. A fix becomes the step `Fix [R<n> <ID>] <title>` of the task that declares the file. Each file of the fix diff becomes an allowed file of that task. A later item becomes a line in `## Notes`. The lint must pass on the new `tasks.md`, and the decision approves it.
- One implementer fixes all the open tasks. Then the final task runs the full suite.
- A review after the first one gets `PREVIOUS` and `CHANGED`, and marks each new finding.

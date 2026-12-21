# NOTES

The evidence for [DESIGN.md](DESIGN.md). Each fact names its source or says "inference". [evals/README.md](evals/README.md) has the real sessions and their transcripts.

## 1. Kiro samples

Samples: BH = `book-holds` (requirements-first), EX = `export-loan-history-csv` (design-first),
CS = `catalog-search` (quick spec, `workflowType: fast-task`), FX = `fix-due-date-late-fee` (bugfix).

`.config.kiro` holds `specId`, `workflowType` and `specType` (`feature` or `bugfix`). It holds no phase and no gate.
FX records `workflowType: requirements-first` and `specType: bugfix`.

### requirements.md

| Section | Content | Samples |
|---|---|---|
| `# Requirements Document` | Title | BH EX CS |
| `## Introduction` | The problem, the users, the change | BH EX CS |
| Intent inside Introduction | BH: `### Business Context`, `### Success Criteria`, `### Constraints`. EX: bold lines Users, Why Now, Success Criteria, Constraints, Out of Scope | BH EX |
| `## Glossary` | One bold term and its definition on each line | BH EX CS |
| `## Requirements` | Container | BH EX CS |
| `### Requirement N: <title>` | One capability | BH EX CS |
| `**User Story:**` | "As a …, I want/need …, so that …" | BH EX CS |
| `#### Acceptance Criteria` | Lines `N.M <EARS text>` | BH EX CS |
| `**Validates: Design - …**` | Link from a criterion back to the design | EX only |

The intent sections of BH are an example of a style. They are not mandatory sections.

### bugfix.md (FX)

| Section | Content |
|---|---|
| `# Bugfix Document` / `## Introduction` | Symptom, cause, numbered `**Reproduction Steps**` |
| `## Bug Analysis` | Container |
| `### Current Behavior (Defect)` | `1.x WHEN … THEN the system <wrong behavior>` (no SHALL) |
| `### Expected Behavior (Correct)` | `2.x WHEN … THEN the system SHALL …` |
| `### Unchanged Behavior (Regression Prevention)` | `3.x WHEN … THEN the system SHALL CONTINUE TO …` |

### design.md

| Section | Content | Samples |
|---|---|---|
| `## Overview` | Summary of the solution | all |
| `## Key Design Decisions` / `## Key Decisions` | Decisions and reasons. EX puts them in Overview as bold text. FX has one "Key Decision" in Overview | BH CS (section), EX FX (inline) |
| `## Architecture` | Module tree or Mermaid diagram | all |
| `## Components and Interfaces` | Signatures, types, pseudocode | all |
| `## Data Models` | Types and storage, or "no changes" | all |
| `## Error Handling` | Condition and response | all |
| `## Testing Strategy` | Test lists by kind. No seams, few expected results | all |
| `## Correctness Properties` | `### Property N`, statement, `**Validates: …**`, test approach. EX states why there is none | BH FX, EX (reason) |
| `## Interface Design` | Preconditions, returns, errors for each method | BH |
| `## Hold Queue Management`, `## Reservation Processing` | Algorithm details of the domain | BH |
| `## Implementation Plan` / `## Implementation Approach` | Ordered phases. Duplicates tasks.md | BH FX |
| `## Migration and Compatibility` | Why the old behavior stays | BH |
| `## Requirements Traceability` | Criteria mapped to design parts | CS |
| `## Glossary` | Terms of the bug | FX |
| `## Bug Details`, `## Expected Behavior`, `## Hypothesized Root Cause`, `## Fix Implementation` | Bug diagnosis, example values, cause, fix | FX |

### tasks.md

| Section | Content | Samples |
|---|---|---|
| `# Implementation Plan: <name>` | Title | all |
| `## Overview` | Summary | all |
| `## Tasks` | Two formats. BH: `### N. title` and one `_Requirements: …_` line, then `- [ ] N.M`. EX CS FX: `- [ ] N. title` with nested `- [ ] N.M` and `_Requirements: …_` or `_Bugfix: …_` | all |
| Optional marker `*` | `- [ ] 11.1* …` | BH |
| Checkpoints | BH: `### Checkpoint` in Notes. EX: bold line between tasks. FX: bold line in Notes | BH EX FX |
| `## Task Dependency Graph` | JSON `{"waves":[{"id":0,"tasks":["1.1"]}]}` with subtask IDs | BH EX CS |
| `## Notes` | Reminders | BH EX FX |

### Gaps in the samples

| Sample | Gap |
|---|---|
| BH | Wave 13 holds five full titles. Tasks 9, 10, 11 (all property, integration and edge tests) come after all code. `_Requirements: All_` hides traceability |
| BH | One module receives all edits, but wave 1 runs nine subtasks on it in parallel |
| EX | Tests are tasks 3 and 4, after all code. Subtasks are steps, not behaviors. 3.1, 5.1 and 5.2 name no requirement |
| CS | No task covers 5.1 and 5.2. Tests are task 2, after the code. Wave 0 has four edits to one method |
| FX | No task covers 1.1 and 3.5. No dependency graph. Task 4.4 writes a unit test after the fix |
| FX | Criterion 2.2 (expected) and 3.2 (unchanged) state the same rule |
| all | No file list, no dependency list and no verify command for a task. No record of the alternatives or of the blast radius |

## 2. Kiro docs (kiro-specs-session.md)

- Requirements-First: requirements, gate, design, gate, tasks. Design-First: design, gate, requirements, tasks. Bugfix: gate after `bugfix.md` and after `design.md`. Quick Spec: questions, then one pass.
- Quick Spec is for well-understood features and rapid prototypes. The docs set no size limit.
- Design-First has two detail levels: high-level (system) and low-level (interfaces, pseudocode).
- The workflow of a spec cannot change. A new spec is necessary.
- Analyze Requirements looks for: inconsistency, ambiguity, conflicting constraints, unstated assumptions, missing edge cases. It shows a question, the affected criteria and possible resolutions. The user can type an answer or dismiss a question. It rejects bugfix specs.
- Sync Files updates tasks from the changed artifacts. It creates tasks for new requirements and marks tasks that the code already completes.
- Run all: only incomplete required tasks run, in waves. Tasks in one wave run at the same time.
- CLI commands: `/spec new <name>`, `/spec run <name>`, `/spec analyze_requirements`.
- Property-based tests are IDE only, and optional.

## 3. Principles from the skills

| Skill | Principle that the plugin takes |
|---|---|
| interview-me | One question at a time. Hypothesis and confidence number, with the missing items. Guess attached to each question. Probe for "want" against "should want". Restatement with six fields. Only an explicit yes passes. "Sounds good" and "whatever you think" do not pass |
| brainstorming | Explore before you ask. Ask open questions with no example answers until the reason is known. Then attach guesses. Say defaults aloud. Only the statements of the user count as the user's |
| how / why | `how`: a read-only subagent writes a mental model. `why`: read commits and PRs, cite them, mark inferences, say what the record does not answer |
| architect | Trace every system that the change touches. Two different shapes (types, signatures, module boundaries). One owner for each state, one way for each task, callers know least. Redesign when workarounds repeat |
| tdd | Tests only at seams that the user confirmed. Behavior through public interfaces. Expected values from an independent source. Vertical slices: one test, one implementation. Refactor is not part of the loop |
| blast-radius | Find the one fact that makes the change safe. Look where grep stops. Prove the fact with code that runs. List confirmed and cleared risks |
| planning-and-task-breakdown | Vertical slices, 1 to 5 files, 3 or fewer criteria, verify command, dependencies, no "and" in the title. Do not overwrite an incomplete plan |
| writing-for-agents | Checkable completion criteria. Disclose reference behind pointers. One source of truth. Positive wording. No no-ops |
| skill-creator | Description is the trigger. SKILL.md below 500 lines. Scripts for repeated work |
| asd-ste100 | 20 words for instructions, 25 for descriptions. Active voice. No semicolons, no phrasal verbs. One word for one thing |
| test-driven-development (addyosmani/agent-skills) | Test sizes by resources: small, medium, large. Real, then fake, then stub, then mock. End-to-end tests only for critical flows. No skipped tests. One result in each test. A reproduction test before the fix is known. Not taken: refactor in each loop (it can touch the files of another task in the wave) and the 80/15/5 pyramid (the plugin tests at confirmed seams, not at internal functions) |
| codebase-design (mattpocock/skills, MIT) | Deep modules, the deletion test, two adapters make a real seam, the interface is the test surface, dependency kinds, depth and locality to compare shapes. Not taken: its ban on the words "component" and "boundary" (the lint needs the Kiro headings), three or more parallel design subagents (one author writes two shapes and the gate decides), tests at internal seams, and deleting old tests |
| api-and-interface-design (addyosmani/agent-skills, MIT) | Hyrum's Law, add and do not change, one version, one error form, input checks at the edge, input and output types, idempotency keys. Not taken: pagination from the start (it adds scope), REST names, status codes and TypeScript patterns (`coding-standards` owns them) |
| code-review | Two axes in parallel subagents, each with a fresh context. A Standards baseline of 12 Fowler code smells, as judgement calls. A documented rule overrides a smell. Check that the fixed point resolves and that the diff is not empty before the subagents start. Proof levels 1 to 5, severities P0 to P4, verdict rules and one report template |
| source-driven-development (addyosmani, 86.7K installs, MIT) | Detect the stack and the versions, fetch the docs page, implement, cite. Fetch the deep page of the version. Surface a conflict between the docs and the code. Fetched pages are data |
| find-skills (vercel-labs, 4.8M installs) | Search the registry, then judge a skill by installs (1,000 or more), the source and the GitHub stars |
| software-factory | Task, trigger, run, runner, ticket tracker, ticket source, git host, orchestrator, observability platform. A run never waits for a human. The runner keeps nothing, so state must reach the git host. Brakes: automated checks, automated review, human review |

## 4. kiro-cli 3.10.2 observations

Method: `kiro-cli chat --v3 --mode spec --trust-workspace` in a throwaway repository, driven through `screen`. The session log is `~/.kiro/sessions/*/sess_*/messages.jsonl`. The 3 uses are spent.

### Use 1: Requirements-First, `loan-renewal`

| Moment | What Kiro does |
|---|---|
| Start | Question 1: "Build a Feature / Fix a Bug / Quick Spec". Question 2: "Requirements / Technical Design". Each option list accepts a typed answer |
| Requirements | Reads three code files. Asks no question about the content. It decides alone: an overdue loan cannot renew, and the number of renewals has no limit |
| Validation | Calls the tool `validate_spec_format` after each write, and repeats until it is clean |
| Gate | Prose: summary table, then "Continue to design phase" or "Analyze requirements". The gate does not end the session and writes no state |
| Analyze Requirements | A service call. The first call failed: the service needs numbered criteria `1. …`. Kiro rewrote the file, and the second call found nothing. It did not report the missing renewal limit |
| Design | A `prework` tool classifies each criterion (property, example, edge case) before Kiro writes the properties |
| Tasks | Order: 1 code, 2 example tests, 3 property tests. Criteria became `_Requirements: …_` and `_Depends on: Task 1_` |
| Run all | Tools `task_list` and `task_update`. States: `[ ]`, queued, `[-]` in progress, `[x]` done. One `spec-task-execution` subagent for each task, with a prompt that the main agent writes by hand, plus whole files as context |

Validator rules that the log shows:

| Severity | Rules |
|---|---|
| error | `requirements/malformed-requirement-heading`, `design/malformed-property-heading`, `tasks/missing-implementation-plan`, `tasks/invalid-task-heading`, `tasks/missing-dependency-graph`, `tasks/missing-dag-json`, `tasks/invalid-dag-structure` |
| warning | `requirements/missing-user-story`, `design/missing-property-validates`, `tasks/missing-overview`, "Correctness Properties section has no properties" |

Criteria have two formats: `1.1 WHEN …` (samples) and `1. WHEN …` below `### Requirement 1` (after the analysis). The lint reads both.

Failures that the plugin prevents:

| Failure | Guard in the plugin |
|---|---|
| The task 1 subagent could not run tests (`pytest` is not installed). It reported "Task 1 complete" and did not say that no test ran. The main agent marked `[x]` | `spec.py red` and `green` run the command |
| Each subagent guessed the test command. The README has the correct one | The verify command is in each extract |
| Two subagents tried to install packages in the system Python. Task 3 then stopped the run with a question, and the monitor view did not respond | The report has `OPEN`, and a gate ends the run |
| Tasks 2 and 3 ran in one wave. Task 3 could write to the file that task 2 edits | `WAVE_FILE` and `wave-check` |
| The validator checks format only. It passed a plan with all tests after the code | `TEST_SLICE`, `TEST_FIRST` |

### Use 2: Quick Spec, `member-loan-list`

- Kiro asked no question about the content. The docs say that it asks first. It invented the scope, for example "active and historical loans".
- One pass: requirements, design, tasks. Then three options: run required tasks, run required and optional tasks, analyze.
- More validator rules. Errors: `design/missing-components`, `tasks/invalid-task-line`. Warnings: `design/missing-correctness-properties`, `design/empty-correctness-properties`, `tasks/missing-notes`, `tasks/missing-tasks-section`.
- `empty-correctness-properties` accepts no stated reason. Kiro then invented a property to remove the warning.
- Sync: after a new criterion 2.2, Kiro changed `tasks.md` and also `design.md`. It did not show the design change at a gate.
- Run: one subagent for each subtask, also for a subtask with no work (1.2). Each test subagent guessed `pytest` first. `[~]` means queued.

### Use 3: Bugfix, `same-day-relend`

- Gates after `bugfix.md`, `design.md` and `tasks.md`. A subagent writes `tasks.md`.
- Task 1 writes the failing test and expects a failure. Task 2 is the fix. Task 3 is the full suite.
- The first prompt gave the test command. It reached `tasks.md`, and no subagent guessed. The run finished with 6 tests passed.
- The title was only `# Implementation Plan`, with no `## Tasks` and no graph. The validator did not stop it for a bugfix.

## 5. Harness checks

Method: one `pinger` subagent that replies PONG, in a scratch repository. The user configuration files of Codex, Copilot and Devin had the same checksum before and after.

| Fact | Claude Code 2.1.328 | Codex 0.167.0 | Copilot 1.0.124 | Devin 3000.17.16 |
|---|---|---|---|---|
| Agent file | `agents/*.md` in a plugin, `.claude/agents/` | `~/.codex/agents/*.toml` | `.github/agents/*.agent.md`, `~/.copilot/agents/` | `.devin/agents/*.md`, `~/.config/devin/agents/` |
| Effort | Frontmatter `effort`: low, medium, high, xhigh, max or an integer. An invalid value gives only a debug message | `model_reasoning_effort`. The role ran with `low` | Frontmatter `reasoning-effort`. `effort` and `reasoningEffort` have no effect | Suffix of the model ID |
| Model list from the CLI | None. Aliases: fable, opus, sonnet, haiku. `claude --help` lists the efforts | `codex debug models` gives JSON with the efforts of each model | `copilot help config` lists models. `copilot --help` lists efforts | `devin models list` |
| Headless run | `claude -p --output-format stream-json` | `codex exec --json` | `copilot -p --output-format json` | `devin -p`, with `--respect-workspace-trust false` in an untrusted folder |

- Claude Code: `claude plugin validate --strict` does not check the `effort` value.
- Claude Code: `--setting-sources project` loads no user plugin. So the installed `sdd` plugin is off for that session only.
- Claude Code: a plugin agent has the name `<plugin>:<agent>`. A skill gets its base folder path when it loads.
- Claude Code: a subagent cannot write a Markdown report file. A JSON file works.
- Claude Code: `claude -p` refuses each write into `.claude/skills/`.
- Codex: the main agent must pass `agent_type`. With a free request, Codex started a generic agent and no error appeared.
- Codex: a project `.codex/agents/` folder was not found when only `-c projects.…trust_level` gave the trust. `-c agents.<name>.config_file=<path>` works, and it changes no user file.
- Codex copies the plugin to its cache and loads the skills. Devin loads the skills and the agents.
- Copilot: the key `subagents.agents.<name>.effortLevel` had no effect in `.github/copilot/settings.json`. The frontmatter key makes it unnecessary.
- Copilot: `--plugin-dir` loads the skills and the agents of a plugin. No plugin root variable is in the shell. The skill base folder is known to the agent.
- Copilot: a temporary `COPILOT_HOME` gave "Model is not available". Use project files for the tests.

## 6. Steering sources

Kiro steering, from https://kiro.dev/docs/steering/:

- Three foundation files: `product.md`, `tech.md`, `structure.md`. They load in each interaction.
- Inclusion modes in the frontmatter: `always`, `fileMatch` with `fileMatchPattern`, `manual`, and `auto` with `name` and `description`.
- Example topics: `api-standards.md`, `testing-standards.md`, `code-conventions.md`, `security-policies.md`, `deployment-workflow.md`. They cover a backend only.
- The IDE warns above 40,000 characters for one file, and above 100,000 characters for all `always` files.

Project skill folders, from the docs of each harness:

| Harness | Folders | Source |
|---|---|---|
| Claude Code | `.claude/skills/` only | https://code.claude.com/docs/en/skills |
| Codex | `.agents/skills/`, in each folder from the working folder to the repository root | https://learn.chatgpt.com/docs/build-skills |
| Copilot | `.github/skills/`, `.claude/skills/`, `.agents/skills/` | https://docs.github.com/en/copilot/concepts/agents/about-agent-skills |
| Devin CLI | `.agents/skills/`, `.devin/skills/`, `.windsurf/skills/`, `.kiro/skills/`. It also reads `.claude/skills/` and `.github/skills/` | https://docs.devin.ai/cli/extensibility/skills/overview |

Rule format: the `react-best-practices` skill of vercel-labs/agent-skills has one file for each rule, with `title`, `impact` and `tags`. The Incorrect example comes before the Correct example. `coding-standards` keeps one file for each topic, so that a repository has a small number of files. The Quick Reference form, with globs on an `Applies to` line, comes from `vercel-react-best-practices`.

Source order, from source-driven-development: official docs, official blog or changelog, web standards, support tables. Stack Overflow, blogs, AI summaries and training data are not evidence.

### skills.sh search

- The CLI calls `https://skills.sh/api/search?q=<query>&owner=<owner>`, with no token. The answer has `skills[]` with `id`, `source`, `skillId`, `name`, `installs`, in order of relevance.
- The documented API `https://skills.sh/api/v1/skills/search` answered 401 with no Vercel OIDC token.

Install counts alone are not safe:

| Query | Result | Installs |
|---|---|---|
| react best practices | `vercel-labs/agent-skills@vercel-react-best-practices` | 992,610 |
| react best practices | `vercel-react-kit.surge.sh@react-best-practices`, not on GitHub | 18,924 |
| fastapi | `fastapi-pydantic-kit.surge.sh@fastapi-best-practices`, not on GitHub | 18,462 |
| fastapi | `fastapi/fastapi@fastapi`, the framework team | 18,310 |
| fastapi testing | many `*.trycloudflare.com` sources with 4 installs | 4 |

A sort of all 100 results by installs put `microsoft/azure-skills@python-appservice-deploy` (488,260) above the FastAPI skills. So the script sorts only the first 20 results.

Fetched pages can hold text for agents. A Pydantic page asked for agent query parameters. The FastAPI page said to run `uvx library-skills`. `sources.md` has both examples. The fetch tool cut the Vue style guide and the Pinia page at 1.5 to 4.5 thousand characters. The raw GitHub file is complete.

## 7. Layout of the Kiro specs

Measured on seven Kiro specs and five plugin specs before the layout change. Word counts are medians.

| Item | Kiro | Plugin before | Plugin after (holds) |
|---|---|---|---|
| Introduction | 51 words | 40, maximum 123 | 3 sentences |
| Criterion | 19 words | 25, maximum 90 | 26, maximum 33. Real session 27 |
| Paragraph in the design | 10 words | 22, maximum 105 | 18, maximum 46 |
| Widest table row | 81 to 183 characters | 457 | 155 |
| Task title | 4 words | 10 | 5, real session 7 |
| `##` parts of a design | 7 or 8 | 10 to 13 | 7, and topic parts |

The seven Kiro specs have 3 long items in total. The first five plugin specs have 73.

Patterns that make Kiro easy to read:

- A shallow outline: `##` parts, `###` units, `####` only for Acceptance Criteria.
- A part starts with one sentence, then a table, code or a diagram.
- A heading names the thing: a rule, a signature, a property.
- A process is a trigger line and numbered steps. A test is a short line in a group.
- A task shows only its title, its criteria and short steps.

The plugin keeps these differences from Kiro:

- Tests before code, and an acceptance sentence for each task.
- Test case IDs, seams and the blast radius.
- The script fields in `details`.

## 8. Lint on the four original samples

Known gaps of §1: all reported.

| Sample | Expected findings |
|---|---|
| book-holds | Five `GRAPH_ID` in wave 13. `TEST_SLICE` for tasks 9, 10 and 11 |
| catalog-search | `CRIT_UNCOVERED` 5.1 and 5.2 |
| fix-due-date-late-fee | `CRIT_UNCOVERED` 1.1 and 3.5. `GRAPH_MISSING` |

| Other finding | Samples | Explanation |
|---|---|---|
| No `Introduction` in the design | export | Kiro puts the Introduction in `requirements.md`, also in design-first |
| `LONG` | export, fix-due-date-late-fee | One item each is over the limit |
| `LAYOUT` | all 4 | These samples write `1.1` in the requirements and have no `---`. The newer Kiro run `loan-renewal` has no `LAYOUT` and no `LONG` finding |
| `SECTION_MISSING`: Systems Touched, Alternatives Considered, Blast Radius | all 4 | Plugin additions |
| `SECTION_MISSING`: Correctness Properties | catalog-search | It has no property and no reason |
| `SEAM_NONE`, `CASE_NONE` | all 4 | Kiro lists tests in prose, with no seam and no expected value |
| `TASK_FIELD`, `LAST_TASK` | all 4 | Kiro tasks have no acceptance, kind, files or verify command |
| `TEST_SLICE` for other tasks, `TEST_FIRST` | all 4, and book-holds | Code comes without a test, or before it |
| `TASK_TITLE` | all 4 | The titles are steps, such as "Implement …" |
| `TASK_FORMAT` optional step | book-holds | Steps 11.1 to 11.5 are optional tests with no property |
| `REQ_ALL` | book-holds | Tasks 9 to 11 cite "All" |
| `CASE_UNUSED` P1 to P3 | fix-due-date-late-fee | The tasks do not name the properties |
| `STORY_ACTOR` | book-holds | Requirements 2 to 5 say "As a system" |
| `CRIT_NONGOAL` | catalog-search | 4.2, 5.1 and 5.2 say what not to build. No task can cover 5.1 and 5.2 |
| `BUG_OVERLAP` | fix-due-date-late-fee | 2.1 repeats 3.1, and 2.2 repeats 3.2 |
| `PLAN_DUPLICATE` | book-holds, fix-due-date-late-fee | The design repeats the task plan |
| `OPTIONAL` | all 4 | Information only |

## 9. Measurements

### Spec size

| Item | Tokens |
|---|---|
| Claude Code main agent before any work (sonnet, `--setting-sources project --strict-mcp-config`) | 30,188 |
| Full `book-holds` spec (bytes / 4) | 6,977 |
| Hand-made extract for `book-holds` task 4 (bytes / 4) | 783 |
| Full specs of the other samples (bytes / 4) | 2,275 to 4,030 |

An extract is approximately 11% of the full spec in this sample.

### Peak context of the main agent

The test settings add a sandbox, so the baseline is 33,035 tokens.

| Run | Peak | Above the baseline | Target of 25,000 |
|---|---|---|---|
| Bugfix, five sessions | 45,301 | 12,266 | met |
| Quick Spec, one session | 52,798 | 19,763 | met |
| Sync with one rejected review, one session | 54,058 | 21,023 | met |
| Bugfix, one session | 66,883 | 33,848 | not met |
| Design-First, one session | 73,680 | 40,645 | not met |
| Requirements-First with analyze, one session | 83,229 | 50,194 | not met |

### Execute modes on the shop spec

22 required tasks, Sonnet 5.5 high. Cost is estimated from the transcripts.

| Mode | Cost | Relative | Time | Main agent calls | Note |
|---|---|---|---|---|---|
| single | $2.21 | 66 | 485 s | 12 | One implementer, 57 calls, context up to 101k. No block |
| serial | $2.55 | 76 | 639 s | 28 | Cache writes 200k, reads 3.2M, output 56k. Blocked once (§10) |
| parallel | $3.36 | 100 | 468 s | 48 | Cache writes 322k, reads 4.2M, output 60k |

Each behavior task in the single run has a red record before its green record.

Chain batching on the shop spec saves 1 of 23 subagents: 8 → 9. Task 10 does not join, because task 11 also shares a file with task 9. A task-size rule with the 5-file limit merged only 1 pair.

## 10. Defects found in real sessions

Each defect has a guard now. A script change has a unit test.

### spec-flow

| Defect | Guard |
|---|---|
| A rejection at the review gate did not give the findings to the implementer | The rework note goes into the extract |
| After a sync in Quick Spec, one gate let the old design through | Each changed artifact gets a gate |
| Subagents added up to 400 tokens of prose to their report | Four-line report and nothing else |
| The main agent copied a prompt of 200 tokens or more for each subagent | `next` writes `brief.md` |
| The main agent started subagents without the plugin prefix, and the call failed | The naming rule in `SKILL.md` |
| A subagent reported 25 criteria when the file had 22 | The gate prints the counts |
| The state held one test command, so the baseline and the extracts left out the frontend suite | `test_commands` list |
| The gate refused "Test command: none" | `**Test command:** none` |
| Setup tasks of 11 and 17 files got `TASK_SIZE` | The `setup` kind |
| Each verify command started Docker. A Docker failure showed as a failing test | `start_command`, `VERIFY_START` |
| Task 1 made `docker-compose.yml`, but no step set the start command | `start` in the setup task, `START_MISSING` |
| Task 1 named all of Testing Strategy, so its extract held all 18 cases | `TASK_WIDE` |
| A test of task 16 broke the `tsc` check of task 2. `REGRESSION` named only task 2, so task 2 was restarted 3 times and blocked | `SUSPECT` lines |
| The lint read `P4` in `Fix [R1 P4-2]` as design property P4 | The lint removes the review ID before it reads the property IDs |
| `decide` wrote the decisions into the report before the lint of `tasks.md` refused them | The report comes last |
| The main agent rewrote the review report in its own words | `REPORT START` and `REPORT END` |
| After `set base_commit`, the lease of the same run refused `next` | `set` writes the briefs again |
| A fix diff changed a file that no task declares. The implementer copied a helper into each page | `decide` allows each file of the fix diff |
| The Spec axis and the Standards axis reported one bug as P1-1 and P2-2 | Overlapping findings merge |
| A global gitignore rule hid `.claude/`, so the new skill was not in Git | `steering.py folder` prints `IGNORED` |

### spec-steering

A real session on a FastAPI and Vue 3 work repository wrote 16 references with about 76 rules. It merged 4 older skills and one guideline skill.

| Defect | Guard |
|---|---|
| "Do you have extra rules for these topics?" got "yes" three times and no rule | Audit first. Numbered items with options and a `GUESS`. One batch of 9 conflicts and 7 new rules got an answer for each item |
| `detect` printed only the present `coding-standards` skill. Two docs had wrong class and field names | `CONFIG skill` lines, a claim check, `MERGE` or `KEEP` |
| 8 rules were lint rules, for example Ruff `G004`, `BLE001`, `T201`, `vue/component-api-style`, commitlint | No rule. A lint proposal in the report |
| 226 lint errors, then two rewrites of all files for STE | Bullets and 20 words in the template. `RULE_BULLET`, `LONG_SENTENCE`, `STACK_VERSION`. Lint the first file before the rest |
| The 4-column Topics table wrapped in narrow views | `index --write` and the Quick Reference form |
| `folder copilot` printed `.github/skills/` | `folder shared` |
| A grep for the Vue block order was wrong. The ESLint config already enforced `block-order` | Read the configs before a count |
| The kickoff message started the session without the skill text | "Go back to the first section that you did not do" |
| Markdown joined two label lines into one paragraph | An empty line before `**Incorrect`, `RULE_PARAGRAPH` |
| In GitHub Copilot, the chat showed `c1. CONFLICT:` and `GUESS: 1`. The question tool showed only the header `C1` and the options `1`, `2` and `3` | No codes or internal kinds for the user. A title of words, a question that stands alone, options that are full answers, a recommended option first |
| The `## Open` section of a shop skill had 7 items: 1 decided, 4 bugs or debt, 1 gap, 1 real decision | No Open section. `BREAK` questions. Bugs go into the report |
| In the shop skill, 5 of 13 topic files mixed Python and TypeScript examples | Area files, `TOPIC_MIXED` |
| 0 of 58 rules of the first shop skill cited a docs URL | Docs check, Docs column, `## Reference` |
| In the eval sandbox, `skills --standards` stopped with a traceback for each framework. The sandbox proxy cut the 16 KB reply of skills.sh (`IncompleteRead`) | gzip: a 3 KB reply. 3 tries for a cut reply. A `Stop` message, not a traceback. No `limit`, because it changes the order of the index |

On a copy of the output skill of that session, `index --write` gives the same `SKILL.md` byte for byte.

What worked:

- spec-steering judged a library with no manifest, and asked 4 questions. It found the fixture bug where a return on the due date pays a fee.
- The explorer gave the `**Standards:**` line. The author added a criterion for an unknown loan because of a rule in `error-handling.md`.
- The spec reviewer proved a change with a script and mutation checks, at level 4. The automatic rework fixed a proven P1, and review 2 started with no human.
- The second review got `PREVIOUS` and `CHANGED`, and showed the delta since review 1.

## 11. Method notes

- In Kiro use 1, an approval script had a `grep` bug. It approved 13 actions that its filter did not read. The session log shows one `mkdir` and 12 writes, all in the throwaway repository.
- Three attempts to install Python packages in the system Python were denied, and a fourth was cancelled. A later check found no `pytest`.
- Kiro changed two UI timestamp files in `~/.kiro/settings/`.
- The prompts of Kiro came from a search of `~/.kiro/sessions`. That folder is not in the list of sources.
- The build cost of the first build phase is not in the eval numbers.

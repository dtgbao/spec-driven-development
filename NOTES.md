# NOTES

The evidence for [DESIGN.md](DESIGN.md). Each fact names its source or says "inference". [evals/README.md](evals/README.md) has the results of the real sessions.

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

## 2. Kiro docs

Source: https://kiro.dev/docs/specs/. The transcript `kiro-specs-session.md` is one folder above this repository, and Git does not hold it.

- Requirements-First: requirements, gate, design, gate, tasks. Design-First: design, gate, requirements, tasks. Bugfix: gate after `bugfix.md` and after `design.md`. Quick Spec: questions, then one pass.
- Quick Spec is for well-understood features and rapid prototypes. The docs set no size limit.
- Design-First has two detail levels: high-level (system) and low-level (interfaces, pseudocode). The [page](https://kiro.dev/docs/specs/feature-specs/tech-design-first/) of 2026-08-04 recommends high for complex systems, teams, compliance and the port of a design document. It recommends low for prototypes, feasibility checks and solo work. It gives no other reason and no step from high to low. Its tasks phase is "identical to Requirements-First".
- Infrastructure tools, read on 2026-12-29. Use in the [Stack Overflow survey of 2026](https://survey.stackoverflow.co/2026/technology/data/cloud-plat): Terraform 18.3%, Ansible 12.0%, OpenTofu 4%, Pulumi 2.0%. Encore is not in the list. [Encore](https://encore.dev/docs) has a free SDK for TypeScript, Go, Python and Rust. Its [paid platform](https://encore.dev/pricing) creates the resources, only on AWS and Google Cloud. If you self-host, you provide the infrastructure.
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
| frontend-ui-engineering (addyosmani/agent-skills, MIT) | Composition, data apart from display, the smallest scope for a state, loading, empty and failed views, undo of an early result, focus, contrast, tokens, no default look. Rewritten for web, phone and desktop. Not taken: file names and hooks of React, Tailwind classes, fixed breakpoints, ARIA code, the 200-line limit (`coding-standards` owns them) and the search for reference screens (it adds scope) |
| observability-and-instrumentation (addyosmani/agent-skills, MIT) | A question before each log, the table of signals, an event name with fields, the levels, a mandatory correlation ID, the name of the trigger, a log for each outside call, no private data. Also rate, errors and duration, labels from a small set, percentiles, spans, context and samples. The alert rules are in `devsecops`. Rewritten for each platform. Not taken: an `x-request-id` that anybody can set, metrics for each route as a duty (they need a server), dashboards, the gate before a launch, and the code: `recordException` and `sdk-trace-node` are deprecated |
| composition-patterns, react-best-practices (vercel-labs/agent-skills, MIT) | Compound components in place of boolean props, state in a provider, logic in hooks, a request cache for server data, no request chain. Not taken: rules for one React version, memo rules and bundle rules (`coding-standards` owns them) |
| show-me | The smallest view that shows the point: pseudocode, call tree, component tree, file tree, Mermaid, `diff`. Not taken: the HTML page, because a design is one Markdown file |
| code-review | Two axes in parallel subagents, each with a fresh context. A Standards baseline of 12 Fowler code smells, as judgement calls. A documented rule overrides a smell. Check that the fixed point resolves and that the diff is not empty before the subagents start. Proof levels 1 to 5, severities P0 to P4, verdict rules and one report template |
| source-driven-development (addyosmani, 86.7K installs, MIT) | Detect the stack and the versions, fetch the docs page, implement, cite. Fetch the deep page of the version. Surface a conflict between the docs and the code. Fetched pages are data |
| find-skills (vercel-labs, 4.8M installs) | Search the registry, then judge a skill by installs (1,000 or more), the source and the GitHub stars |
| software-factory | Task, trigger, run, runner, ticket tracker, ticket source, git host, orchestrator, observability platform. A run never waits for a human. The runner keeps nothing, so state must reach the git host. Brakes: automated checks, automated review, human review |
| supabase-postgres-best-practices (supabase/agent-skills, MIT, version 1.1.1, commit `c9be0e9`) | Taken in full as `skills/database-design/references/postgres/`, with its license. Its structure is also the form of the other engines. Not taken: `_sections.md`, because `SKILL.md` has the categories. Corrections: see below |
| codeguard (cosai-oasis/project-codeguard, CC BY 4.0, version 2.0.0) | Taken in full as `skills/security/references/`, with a credit in `skills/security/LICENSE`. The words of the rules stay. Changed: the layout, 24 of the 28 code blocks became words, and the implementation checklists are a part of the rules. Its report is `templates/report.md`, with one new line about the proof. Added: `llm-apps`, a `Verify` part for each topic, and the rules that only `app-security` had. Not taken: a mandatory report in a run of `spec` |

The copy of `supabase-postgres-best-practices` has corrections in four files. The PostgreSQL and PgBouncer docs, and `tests/sql_check.py` on PostgreSQL 18, are the evidence:

| File | Source | Correction |
|---|---|---|
| `security-rls-performance` | Revokes `execute` on the policy function from `authenticated` | That role needs the right, or each query fails with `permission denied for function` |
| `schema-primary-keys` | UUIDv7 needs the extension `pg_uuidv7` | `uuidv7()` is built in from version 18 |
| `schema-partitioning` | `vacuum` locks the table | A plain `vacuum` permits reads and writes |
| `conn-prepared-statements` | No prepared statements in transaction pooling | PgBouncer tracks them from 1.21, with `max_prepared_statements` |

`tests/sql_check.py` on 2026-12-25: PostgreSQL 18, MySQL 8.4, SQL Server 2025 and Oracle Database Free, 0 problems, 154 seconds with 2 GB of Docker memory. It found that Oracle 26 accepts `(a, b) > (x, y)`. It also proved that a MySQL queue with no index gives the second worker no job. Three examples did not run in full, because the images have no full-text part: `advanced-full-text-search` of SQL Server and Oracle, and the search index of `advanced-json-indexing` of Oracle. The docs are their only evidence.

## 4. kiro-cli 3.10.2 behavior

Source: the session logs of three runs in a throwaway repository: Requirements-First, Quick Spec and Bugfix. The 3 uses are spent.

### Workflow

| Moment | What Kiro does |
|---|---|
| Start | Question 1: "Build a Feature / Fix a Bug / Quick Spec". Question 2: "Requirements / Technical Design". Each option list accepts a typed answer |
| Requirements | Reads the code. Asks no question about the content, and decides alone. Example: the number of renewals has no limit |
| Validation | Calls the tool `validate_spec_format` after each write, and repeats until it is clean |
| Gate | Prose: summary table, then the next options. The gate does not end the session and writes no state |
| Analyze Requirements | A service call that needs numbered criteria `1. …`. It did not report the missing renewal limit |
| Design | A `prework` tool classifies each criterion (property, example, edge case) before Kiro writes the properties |
| Tasks | Order: code, example tests, property tests. Links: `_Requirements: …_` and `_Depends on: Task 1_` |
| Run all | Tools `task_list` and `task_update`. States: `[ ]`, `[~]` queued, `[-]` in progress, `[x]` done. One `spec-task-execution` subagent for each task or subtask, also for a subtask with no work. The main agent writes each prompt by hand and adds whole files |
| Quick Spec | One pass: requirements, design, tasks. The docs say that it asks first, but it asked nothing and invented the scope. Then three options: run required tasks, run all tasks, analyze |
| Sync | A new criterion changed `tasks.md` and also `design.md`. No gate showed the design change |
| Bugfix | Gates after `bugfix.md`, `design.md` and `tasks.md`. A subagent writes `tasks.md`. Task 1 is the failing test, task 2 the fix, task 3 the full suite |

### Validator rules

| Severity | Rules |
|---|---|
| error | `requirements/malformed-requirement-heading`, `design/malformed-property-heading`, `design/missing-components`, `tasks/missing-implementation-plan`, `tasks/invalid-task-heading`, `tasks/invalid-task-line`, `tasks/missing-dependency-graph`, `tasks/missing-dag-json`, `tasks/invalid-dag-structure` |
| warning | `requirements/missing-user-story`, `design/missing-property-validates`, `design/missing-correctness-properties`, `design/empty-correctness-properties`, `tasks/missing-overview`, `tasks/missing-notes`, `tasks/missing-tasks-section` |

- Criteria have two formats: `1.1 WHEN …` (samples) and `1. WHEN …` below `### Requirement 1` (after the analysis). The lint reads both.
- `empty-correctness-properties` accepts no stated reason. Kiro then invents a property to remove the warning.
- A bugfix `tasks.md` passes with no `## Tasks` and no graph.

### Failures that the plugin prevents

| Failure | Guard in the plugin |
|---|---|
| A subagent could not run tests, and reported "Task 1 complete". The main agent marked `[x]` | `spec.py red` and `green` run the command |
| Each subagent guessed the test command, unless the first prompt gave it | The verify command is in each extract |
| Two subagents tried to install packages in the system Python. A task then stopped the run with a question | The report has `OPEN`, and a gate ends the run |
| Two tasks of one wave could write to the same file | `WAVE_FILE` and `wave-check` |
| The validator checks format only. It passed a plan with all tests after the code | `TEST_SLICE`, `TEST_FIRST` |

## 5. Harness checks

Source: one `pinger` subagent that replies PONG, in a scratch repository, with the versions of the table.

| Fact | Claude Code 2.1.328 | Codex 0.167.0 | Copilot 1.0.124 | Devin 3000.17.16 |
|---|---|---|---|---|
| Agent file | `agents/*.md` in a plugin, `.claude/agents/` | `~/.codex/agents/*.toml` | `.github/agents/*.agent.md`, `~/.copilot/agents/` | `.devin/agents/*.md`, `~/.config/devin/agents/` |
| Effort | Frontmatter `effort`: low, medium, high, xhigh, max or an integer. An invalid value gives only a debug message | `model_reasoning_effort`. `low` works | Frontmatter `reasoning-effort`. `effort` and `reasoningEffort` have no effect | Suffix of the model ID |
| Model list from the CLI | None. Aliases: fable, opus, sonnet, haiku. `claude --help` lists the efforts | `codex debug models` gives JSON with the efforts of each model | `copilot help config` lists models. `copilot --help` lists efforts | `devin models list` |
| Headless run | `claude -p --output-format stream-json` | `codex exec --json` | `copilot -p --output-format json` | `devin -p`, with `--respect-workspace-trust false` in an untrusted folder |

- Claude Code: `claude plugin validate --strict` does not check the `effort` value.
- Claude Code: `--setting-sources project` loads no user plugin. So the installed older `sdd` plugin (not this one) is off for that session only.
- Claude Code: a plugin agent has the name `<plugin>:<agent>`. A skill gets its base folder path when it loads.
- Claude Code: a subagent cannot write a Markdown report file. A JSON file works.
- Claude Code: `claude -p` refuses each write into `.claude/skills/`.
- Codex: the main agent must pass `agent_type`. Without it, Codex starts a generic agent and shows no error.
- Codex: it does not find a project `.codex/agents/` folder when only `-c projects.…trust_level` gives the trust. `-c agents.<name>.config_file=<path>` works, and it changes no user file.
- Codex copies the plugin to its cache and loads the skills. Devin loads the skills and the agents.
- Copilot: the key `subagents.agents.<name>.effortLevel` has no effect in `.github/copilot/settings.json`. The frontmatter key makes it unnecessary.
- Copilot: `--plugin-dir` loads the skills and the agents of a plugin. No plugin root variable is in the shell. The skill base folder is known to the agent.
- Copilot: a temporary `COPILOT_HOME` gives "Model is not available". Use project files for the tests.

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

Rule format: the `react-best-practices` skill of vercel-labs/agent-skills has one file for each rule, with `title`, `impact` and `tags`. The Incorrect example comes before the Correct example. `coding-standards` also has one file for each rule. The Quick Reference form, with globs on an `Applies to` line, comes from `vercel-react-best-practices`.

Source order, from source-driven-development: official docs, official blog or changelog, web standards, support tables. Stack Overflow, blogs, AI summaries and training data are not evidence for what is correct. For the choice of a library or an approach, GitHub repositories and blogs are evidence for one fact: what people use (DESIGN.md §8, The approach question).

### skills.sh search

- The CLI calls `https://skills.sh/api/search?q=<query>&owner=<owner>`, with no token. The answer has `skills[]` with `id`, `source`, `skillId`, `name`, `installs`, in order of relevance.
- The documented API `https://skills.sh/api/v1/skills/search` answers 401 with no Vercel OIDC token.
- The reply has 16 KB, and 3 KB with gzip. A sandbox proxy can cut the long reply. The `limit` parameter changes the order of the index.

Install counts alone are not safe:

| Query | Result | Installs |
|---|---|---|
| react best practices | `vercel-labs/agent-skills@vercel-react-best-practices` | 992,610 |
| react best practices | `vercel-react-kit.surge.sh@react-best-practices`, not on GitHub | 18,924 |
| fastapi | `fastapi-pydantic-kit.surge.sh@fastapi-best-practices`, not on GitHub | 18,462 |
| fastapi | `fastapi/fastapi@fastapi`, the framework team | 18,310 |
| fastapi testing | many `*.trycloudflare.com` sources with 4 installs | 4 |

A sort of all 100 results by installs puts `microsoft/azure-skills@python-appservice-deploy` (488,260) above the FastAPI skills. So the script sorts only the first 20 results.

Fetched pages can hold text for agents. A Pydantic page asks for agent query parameters. The FastAPI page says to run `uvx library-skills`. `sources.md` has both examples. The fetch tool cuts the Vue style guide and the Pinia page at 1.5 to 4.5 thousand characters. The raw GitHub file is complete.

## 7. Layout of the Kiro specs

Measured on seven Kiro specs. Word counts are medians.

| Item | Kiro | Plugin |
|---|---|---|
| Introduction | 51 words | 3 sentences |
| Criterion | 19 words | 26, maximum 33 |
| Paragraph in the design | 10 words | 18, maximum 46 |
| Widest table row | 81 to 183 characters | 155 |
| Task title | 4 words | 5 to 7 |
| `##` parts of a design | 7 or 8 | 7, and topic parts |

The seven Kiro specs have 3 long items in total.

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

The lint reports the gaps of §1 that break a link between the documents. The rules for style, length and wording are guidance since 2026-12-29 (DESIGN.md §9), so their findings are not in this table.

| Sample | Expected findings |
|---|---|
| book-holds | Five `GRAPH_ID` in wave 13. `TEST_SLICE` for tasks 9, 10 and 11 |
| catalog-search | `CRIT_UNCOVERED` 5.1 and 5.2 |
| fix-due-date-late-fee | `CRIT_UNCOVERED` 1.1 and 3.5. `GRAPH_MISSING` |

| Other finding | Samples | Explanation |
|---|---|---|
| No `Introduction` in the design | export | Kiro puts the Introduction in `requirements.md`, also in design-first |
| `SECTION_MISSING`: Success Criteria, Out of Scope | all 4 | Plugin additions |
| `CASE_NONE` | all 4 | Kiro lists tests in prose, with no expected value |
| `TASK_FIELD`, `LAST_TASK` | all 4 | Kiro tasks have no acceptance, kind, files or verify command |
| `TEST_SLICE` for other tasks | all 4 | Code comes without a test, or before it |
| `TASK_FORMAT` optional step | book-holds | Steps 11.1 to 11.5 are optional tests with no property |
| `REQ_ALL` | book-holds | Tasks 9 to 11 cite "All" |
| `CASE_UNUSED` P1 to P3 | fix-due-date-late-fee | The tasks do not name the properties |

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

These runs are from the versions with a subagent `spec-author`. The main agent now writes the documents, so its peak is higher. No run has measured it yet.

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

| Mode | Cost | Relative | Time | Main agent calls | Cache writes | Cache reads | Output |
|---|---|---|---|---|---|---|---|
| single | $2.21 | 66 | 485 s | 12 | | | |
| serial | $2.55 | 76 | 639 s | 28 | 200k | 3.2M | 56k |
| parallel | $3.36 | 100 | 468 s | 48 | 322k | 4.2M | 60k |

- The single implementer makes 57 calls, with a context up to 101k tokens.
- Chains save 1 of 23 subagents on this spec. A merge of small tasks up to the 5-file limit joins only 1 pair.

## 10. Verification of the running app

The method comes from the skill [create-verification-skill](https://www.skills.sh/cursor/plugins/create-verification-skill) of Cursor, read on 2026-12-23. The plugin uses its parts (launch, doctor, drive, evidence, cleanup, feature map, one proof run), in its own words. It changes three things: the user selects the tool, a lint checks the skill, and the `spec` skill makes the run a mandatory task.

Facts from the READMEs of the tools and the Claude Code docs, on the same day:

| Fact | Effect |
|---|---|
| A subagent with a `tools` list gets no MCP tool that the list does not name. `disallowedTools` keeps the others | `spec-e2e` has no `tools` list |
| `agent-browser` has `state`, `auth` and `profiles` commands, and `playwright-cli` has `state-save` and `--persistent` | The login does not decide between the two |
| `agent-browser` drives Chrome through CDP. `playwright-cli` also drives WebKit, and generates Playwright code | Playwright in the repository, WebKit or test generation select `playwright-cli` |
| `e2e` drives iOS and Android through its MCP server. Its desktop and Electron engines are experimental | It is the option for mobile, not for desktop |
| `agent-desktop` reads the accessibility tree on macOS, Windows and Linux | It is the option for a native desktop app |

One run on a copy of `evals/fixtures/shop`, with agent-browser 0.38.2:

- Launch takes 14 seconds with Postgres, migrations, seed data, backend and frontend.
- Three features pass from the code blocks of the skill, and the database shows each side effect. The cleanup leaves no process and no container.
- A wait for a text of the old list passes before the new list is there. So `verify.md` tells the author to wait for something new, such as the URL.
- A global `.gitignore` can hide `.claude/`. So `verify.md` checks this before the commit.
- The main agent did this run.

One real session on the same day started `spec-e2e` cold on that copy, with `PROVE … place-order` (Sonnet 5.5, auto permission mode):

- It passed in 37 seconds for $0.28, with 3 shell calls and no denied permission. It had no text except the prompt line, the skill and the agent file.
- The screenshot and the database agree with its report. The cleanup left no process, no container and no changed file.
- It also did the sub-feature with empty fields, which has no commands in the skill.
- It reported one gap: the skill read the stock only after the order, so the change from 2 to 1 was not seen. The agent, the template and the example now read a value before and after the action.
- Old iteration-36 ran a verify-app task on a command-line app, with one failed run and one rework (`evals/README.md`).

## 11. The stack tables

The tables are in `skills/tech-stack/references/`.

Read on 2026-12-25 from the registries (npm, PyPI, pub.dev, crates.io, NuGet, GitHub). `tests/stack_check.py` reads them again: 162 packages, 0 problems.

The order of a row is the use on one registry. A part of the platform has no download number, so its place is a judgment. These defaults are not the most used option:

| Table | Default | Most used | Reason |
|---|---|---|---|
| android | Coil | Glide | Made for Compose |
| flutter | dio | http | Cancel, retry and interceptors |
| flutter | drift | sqflite | Typed queries and migrations |
| electron | electron-store | lowdb | Made for Electron |
| windows | WinUI 3 | Avalonia | The choice of Microsoft |
| windows | EF Core with SQLite | Dapper | Migrations |
| infrastructure | Encore | SST | The resources are in the code of the app, in four languages |

The table `infrastructure` is of 2026-12-29:

- Stack Overflow 2026: Terraform 18.3%, OpenTofu 4%, Pulumi 2.0%.
- [JetBrains, 598 organizations, 2026](https://blog.jetbrains.com/teamcity/2026/10/state-of-cicd-2026-report/): GitHub Actions 47%, GitLab CI 32%, Jenkins 28%.
- Load tests, GitHub stars: k6 32,645, Locust 28,382, JMeter 9,644. No survey with a usable number was found.
- SST 26,517 stars, Encore 12,887, Nitric 2,018.

Four choices differ from official docs or from popularity:

- The Flutter docs recommend `provider`. The table has Riverpod, which has more use.
- The Electron team recommends Forge. Its Vite plugin is experimental, so the table has electron-vite and electron-builder.
- GRDB has fewer stars than Realm and SQLite.swift.
- HeroUI is absent, because Ant Design has more use.

Popular, but absent because nobody maintains them: KeychainAccess, Moya, Hive, Isar, keytar, `backoff` and arq (maintenance only). EncryptedSharedPreferences is deprecated. The package of usehooks.com had its last release in 2023. Tauri 3 is an alpha.

## 12. Flutter with MVVM and DDD

The files are in `skills/design-approaches/references/frontend/flutter/`.

Read on 2026-12-28:

- [Domain-Driven Design principles](https://resocoder.com/2020/03/09/flutter-firebase-ddd-course-1-domain-driven-design-principles/) of Reso Coder, and the folders of its [repository](https://github.com/ResoCoder/flutter-ddd-firebase-course). Its last push was in 2021.
- [Architecting Flutter apps](https://docs.flutter.dev/app-architecture) with its sections, and the folders of its [Compass app](https://github.com/flutter/samples/tree/main/compass_app). The guide names Riverpod and BLoC as other choices for its view models.
- [Dart language evolution](https://dart.dev/resources/language/evolution), [primary constructors](https://dart.dev/language/primary-constructors) and [Effective Dart](https://dart.dev/effective-dart/usage). The code uses the syntax of Dart 3.13: primary constructors, private named parameters and dot shorthands.
- [Flutter Todos](https://bloclibrary.dev/tutorials/flutter-todos/), and the pages Architecture, Modeling State, Naming Conventions, Concepts and FAQs of the `bloc` docs.

| Taken from the Flutter guide | Changed or left out | Reason |
|---|---|---|
| Views, view models, repositories and services, with the rules of who knows whom | `ChangeNotifier` and `Command` became an `AsyncNotifier` or a BLoC | They already have the running and error states |
| The folders, the file names, `Result`, and the fakes in `testing/` | `provider` became Riverpod or `RepositoryProvider` | One tool for the state and the dependencies |
| The view model comes from the router (BLoC) | With Riverpod, the view reads the provider of its view model | A provider has its own life cycle |
| | `freezed` became `Equatable` with primary constructors | No generated code |

`go_router` keeps the page when only the ID of a path changes. Thus each `BlocProvider` of a page has a `ValueKey` with the ID. Without it, the page shows the old order (a widget test proved it).

| Taken from the course and the `bloc` docs | Changed or left out | Reason |
|---|---|---|
| Four layers, and the layers hold the features with a `core/` folder | | |
| Entities, value objects, failures, DTOs, data sources, and one place that catches exceptions | `Either` and the generated unions became `sealed` classes | Dart 3 has them, so no package is necessary |
| The BLoC in `application/`, or use cases with another state library | For Riverpod, the view model is in `presentation/`, as the diagram of the course says | |
| | All packages of the course, such as the ones for injection and routes | They are old |
| | All code of the course | Its license is GPL-3.0 |
| `Equatable`, one state class with a status, `BlocObserver`, `BlocListener`, and the names of the events | One package for each layer, as in Flutter Todos | One app does not need it |

## 13. The commit in DDD + Hexagonal

Read on 2026-12-31. This is a sample of known projects and articles, not a survey.

| Who commits | Source |
|---|---|
| The use case, through a port with only the commit | [fastapi-clean-example](https://github.com/ivan-borovets/fastapi-clean-example), and the guide "Unit of Work & Transactions" of [ardalis/CleanArchitecture](https://github.com/ardalis/cleanarchitecture) |
| The use case, through a unit of work with the repositories | [Cosmic Python](https://cosmicpython.com/book/chapter_06_uow.html), chapter 6 |
| A wrapper around each use case | [modular-monolith-with-ddd](https://github.com/kgrzybek/modular-monolith-with-ddd), [eShop](https://github.com/dotnet/eShop), [buckpal](https://github.com/thombergs/buckpal) |
| The repository | [Three Dots Labs](https://threedots.tech/post/database-transactions-in-go) as the usual choice, and the default of ardalis/CleanArchitecture |

- **Selected:** the port with only the commit. FastAPI has no wrapper for a use case, and a visible commit is easier to follow.
- **Against it:** Three Dots Labs says that two repositories in one transaction often show a wrong aggregate. Thus one aggregate for each use case stays the rule.
- **No adapter:** `AsyncSession` fits a `Protocol` with `async def commit(self) -> None`. ty and a run with SQLite proved it.
- **Between modules:** a public interface and a port of the caller for a read ([example](https://jdutheil.dev/en/blog/modular-monolith-open-host-service-anti-corruption-layer)), and events for a change. modular-monolith-with-ddd permits only events. The approach has the port of the caller, but no public interface: the user found it unnecessary, because only one adapter knows the other module.

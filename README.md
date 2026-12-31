# Spec-Driven Development

A plugin that turns a request into tested code through three artifacts: requirements, design and tasks. It has three rules:

1. You and the agent own the spec. It interviews you, you agree on what to build, and then it writes.
2. Each artifact passes a lint before you see it.
3. Each task proves its own work. A script runs the test: it must fail before the code and pass after it.

Version 0.14.1. It needs Python 3.14 or later, and Git for the history and the review. The scripts use only the standard library.

## Workflow

```mermaid
flowchart TD
  N["/sdd:spec new"] --> I["interview: what and why<br/>no technical topic"]
  I -->|requirements-first| R[requirements] --> G1{{gate}} --> P1["each approach that fits:<br/>you select"] --> D[design] --> G2{{gate}} --> T
  I -->|quick| P2["each approach that fits:<br/>you select"] --> A[requirements + design + tasks] --> G5
  N -->|design-first| P3["each approach that fits:<br/>you select"] --> D2[design] --> G3{{gate}} --> R2[requirements] --> G4{{gate}} --> T
  N -->|bugfix| P["diagnose: prove the bug, find the cause"] --> B[bugfix + design + tasks] --> G5
  P -->|critical fix| P4["each approach that fits:<br/>you select"] --> B
  T[tasks] --> G5{{gate}} --> W
  W["wave: one implementer for each task<br/>red → code → green → wave check"] -->|next wave| W
  W --> E["verify the running app<br/>(with a verify-app skill)"] -->|a flow fails| W
  E --> V["review: Spec and Standards axes, in parallel"] -->|proven blocker, once| W
  V --> G6{{"gate: you decide each blocker"}} -->|fix| W2[one implementer] --> G7["one check of the fixes"]
  G7 -->|yes| V
  G7 -->|no| F[done, no commit]
  G6 -->|no fix| G7
```

The agent asks in rounds of up to 4 questions, with the question tool of your harness. It gives a recommended answer for each one. Up to 3 `spec-explorer` read the code and the web at the same time, so you get no question that they can answer.

**Use a strong model for the session, for example Opus.** The main agent writes the documents and finds the cause of a bug, so its model decides the quality of the spec.

You can stop at each gate and continue later with `/sdd:spec continue <name>`. The gate of the tasks recommends a new session for the code.

## Commands

| Command | Result |
|---|---|
| `/sdd:spec new <request>` | Starts a spec. Name a workflow, or let the agent recommend one. Name a file of `docs/system/` to build a part of that system |
| `/sdd:spec continue <name>` | Continues from the files, in any session |
| `/sdd:spec analyze <name>` | Digs deeper: conflicts, gaps and edge cases of the requirements, or other approaches for the design |
| `/sdd:spec sync <name>` | Updates the later artifacts after an edit. Only the affected tasks run again |
| `/sdd:spec run <name>` | Runs the tasks of an approved plan |
| `/sdd:spec status` | Lists the specs |
| `/sdd:spec scan <codebase or feature>` | Scans the code for weaknesses, proves each one and writes a report with recommended fixes. It changes no code. See [Security scan](#security-scan) |
| `/spec-setup [harness]` | Sets the model and the effort of each subagent. Then offers the `verify-<app>` skill |
| `/spec-setup verify` | Creates or updates the `verify-<app>` skill, which drives your running app |
| `/spec-system <what to build>` | Designs a whole system before its specs: load, shape, technologies with their cost, deployment. Writes `docs/system/<name>.md` |
| `/spec-adr <name>` | Records the decisions of an approved or finished spec in `docs/adr/` |
| `/spec-adr code [path or topic]` | Records the decisions that the current code has |
| `/spec-steering [new\|update]` | Writes the coding standards of your repository as a skill |
| `/spec-steering new spec <name>` | Writes the coding standards of a new project from its spec, before the design |
| `/spec-steering readme` | Writes the project overview in `README.md`, with a pointer in `AGENTS.md` |
| `/tech-stack <need>` | Compares the libraries that fit a need, the most used first, and recommends one. No spec is necessary |
| `/design-approaches <app>` | Compares the structures of the code that fit, with their folder trees, and recommends one. No spec is necessary |
| `/security <change or files>` | Has a checklist for each of 24 topics, from input to firmware. Gives the safeguards and the tests for a change, or checks files for weaknesses with a proof, and writes a report. No spec is necessary |
| `/devsecops <change or files>` | Builds, protects or checks a pipeline: what stops a merge, releases and the way back, dependencies, containers and cloud resources. Recommends the scanners and their stage |

You can also write a normal request, for example "write a spec for holds on loaned books". In Claude Code, `/spec` also works if no other skill has that name. The other skills also have a full command, for example `/sdd:spec-adr`. In another harness, use the name that its list of skills shows.

Select a workflow:

| Workflow | Use it when | Gates before the code |
|---|---|---|
| `requirements-first` | You know the result that you want | requirements, design, tasks |
| `design-first` | You have a technical design (`high`: systems, or `low`: code) | design, requirements, tasks |
| `bugfix` | The behavior is wrong today | one, for all three documents |
| `quick` | The change is well understood, and the requirements and the design need no iteration | one, for all three documents |

At the start, the plugin asks if you want coding standards and a skill that drives your app. If the project has no linter, formatter or type check, it also offers one, in any language. It also offers a hook before each commit and a hook for the agent. It asks one time, and it never replaces a tool that you have.

The design goes from high to low: the systems, a table of the flows, the shared data, then one part for each flow. A flow has all that it needs: its screen, file tree, call tree, pseudocode, errors, test cases and risks. The call tree of a full-stack flow goes from the button to the saved data, and back. Before the design, the agent shows each approach that fits with its new libraries, the most popular first. You decide one time. In a repository with no code, it shows the full library list. Then it asks for the design approach, the coding standards and a skill that drives the app. A design approach is the structure of the code with its folders, for example Layered, DDD + Hexagonal or Vertical slice. The agent shows each option with its diagram, its folder tree and its trade-offs. The design records your choice, and each flow follows it. You get the same question if you ask to refactor a project or to change its folders. It has tables for Python servers, React, iOS and macOS, Android, Flutter, React Native, Electron, Tauri and Windows. For another stack, it reads the official docs. It also tells you when a part of your app no longer fits, for example a handmade task queue. You can ask "any better options for this?" at any time in a spec. The answer comes from these tables or from the official docs.

`bugfix` proves the bug before it writes an artifact. It uses the cheapest proof and stops at the first one that shows the symptom:

1. A failing test.
2. A failing command: the CLI, `curl` or a script.
3. The running app, with your `verify-<app>` skill.
4. No proof: it shows you what it tried and asks for access or a log. It does not guess.

A local fix gets no more questions. You select the approach if the fix changes a public interface, stored data, the owner of a state, a dependency, or more than one module.

## Install

`<plugin>` is the path of this folder.

### Claude Code

For one session:

```bash
claude --plugin-dir <plugin>
```

For all sessions:

```bash
claude plugin marketplace add dtgbao/spec-driven-development
```

```bash
claude plugin install sdd@spec-driven-development
```

No setup is necessary. Run `/spec-setup verify` once in each repository with an app, so that each spec ends with a check of the [running app](#verify-the-running-app). To prevent permission prompts, allow the state script in the settings: `Bash(python3 <plugin>/skills/spec/scripts/spec.py:*)`. For the security scan, add the same rule for `scan.py`. For an installed plugin, use the path that the first prompt shows.

### Codex

```bash
codex plugin marketplace add dtgbao/spec-driven-development
```

```bash
codex plugin add sdd@spec-driven-development
```

Then set the subagents. This writes `~/.codex/agents/spec-*.toml`:

```bash
python3 <plugin>/skills/spec-setup/scripts/spec_setup.py write codex --scope user --set all=gpt-5.6-luna:medium
```

### GitHub Copilot CLI

```bash
copilot --plugin-dir <plugin> --add-dir <plugin>
```

For all sessions, use `copilot plugin marketplace add dtgbao/spec-driven-development` and `copilot plugin install sdd@spec-driven-development`. Copilot refuses this if `~/.copilot/settings.json` has comments or a JSON error.

Then, in your repository. This writes `.github/agents/spec-*.agent.md`:

```bash
python3 <plugin>/skills/spec-setup/scripts/spec_setup.py write copilot --scope project --set all=claude-sonnet-5.5:medium
```

### Devin CLI

```bash
devin plugins install --local <plugin>
```

Then, in your repository. This writes `.devin/agents/spec-*.md`:

```bash
python3 <plugin>/skills/spec-setup/scripts/spec_setup.py write devin --scope project --set all=swe-2-1:medium
```

Then run `/spec-steering` once in each repository. Section [Coding standards](#coding-standards) tells what it writes.

Start a new session after setup. `spec_setup.py models <harness>` lists the models and efforts. `spec_setup.py remove <harness> --scope <scope>` removes the files. Setup never overwrites a file that it did not write, unless you name that file with `--overwrite`.

## Coding standards

`/spec-steering` reads your code, its configs and its history. It asks you only what the code does not show. Then it writes the skill `coding-standards`:

```
.claude/skills/coding-standards/      .agents/skills/ for Codex and Devin, .github/skills/ for Copilot
  SKILL.md                           When to Apply, and one line for each rule
  rules/_topics.md                   the topics, and the files of each area: be, fe, mobile, desktop or all
  rules/<topic>/<area>-<rule>.md     one rule: an impact, a reason, and an Incorrect and a Correct example
```

It proposes topics for each project type: backend, frontend, web, desktop, mobile and library. It shows each path and writes only after your yes. Commit the folder and review it as code. `/spec-steering update` refreshes it after the code changes.

It writes a rule only if no test, linter, formatter or decision record catches a break of it. The rest goes into its report as proposals.

`spec.py` gives each task only the rules that match its files. The main agent, the implementer and the reviewer then obey those rules.

`/spec-steering readme` writes the product, the structure, the stack and the commands into `README.md`. These are the three Kiro files `product.md`, `structure.md` and `tech.md` in one file. It keeps the sections that a person wrote. Then it adds the line `Project overview: README.md` to `AGENTS.md`. `steering.py readme` checks the sections, the tree paths, the command paths, the versions and the pointer.

## System design

One service needs no system design: `spec` asks which approach to use. Use `/spec-system` if the work needs two or more specs, or if the hosting, the load or the cost is open. You select each step in the chat:

1. **Load and limits:** the users, the peak, what must never be lost, the cost limit. For a system that is too slow today, its measured numbers.
2. **Shape:** each shape that can carry the load, with a diagram and with what occurs when a part fails.
3. **Technologies:** each option that fits, with its cost for each month from the official price page.

Then you approve one document, `docs/system/<name>.md`. It has the flows, the riskiest mechanism with its test, the resources, the setup, the deployment and the list of specs. [An example](tests/system/ticket-sales.md) is a ticket shop with 40,000 buyers in 10 minutes. The skill creates nothing in a cloud. You start each step that costs money.

Then start each spec of the list, for example `/sdd:spec new hold-one-seat, from docs/system/ticket-sales.md`. Its decisions are firm: the spec does not ask them again. If a spec must break one, the agent stops and asks you, and it changes the system design first.

## Architecture decisions

After you approve the design, the agent asks if you want to record its significant decisions. On a yes, `spec-adr` writes one file for each decision:

```
docs/adr/0003-keep-the-renewal-in-library.md
  Status, Date, Context, Decision, Rejected, Consequences, and Links to the web: 30 lines or fewer
```

The next spec uses these records. `spec-explorer` reads each ADR that the request touches. If the request goes against one, the interview asks which one applies. The design obeys the others.

You can also start `spec-adr` yourself:

- `/spec-adr <name>` uses an approved or finished spec in `.specs/`.
- `/spec-adr code src/payments` uses the current code. It takes the reasons from the Git history and the docs, and asks you for the others. It invents no reason.

If the repository has ADRs in another folder or form, the skill copies that convention. A changed decision gets a new file, and the old one points to it. `adr.py lint docs/adr` checks the labels, the numbers, the length and the links between the records.

## Verify the running app

Tests do not show that a user can do the flow. `/spec-setup verify` writes a skill that starts your app and uses it as you do by hand:

```
.claude/skills/verify-<app>/      .agents/skills/ for Codex and Devin, .github/skills/ for Copilot
  SKILL.md                        Launch, Doctor, Drive, Evidence, Cleanup
  features/<feature>.md           how a user gets to the feature, the commands and the result
```

It reads the start command, the seed data and the test account from your repository. It recommends one tool and gives the reason:

| App | Tool |
|---|---|
| Web | [agent-browser](https://github.com/vercel-labs/agent-browser), or [playwright-cli](https://github.com/microsoft/playwright-cli) if the repository uses Playwright |
| Mobile | The simulator control of your harness, or [e2e](https://github.com/e2e-inc/e2e) |
| Desktop | [agent-desktop](https://github.com/vercel-labs/agent-desktop) |
| CLI, API | The shell, `tmux` or `curl` |

Then it runs the skill one time to prove it. From that point, each design has cases for the running app:

```markdown
- **V1**: renew loan 1 at the desk, then print the day report → the report shows the due date 2026-03-29 (1.1)
```

The last task of each plan starts `spec-e2e`, which does these flows and keeps screenshots or output as evidence. A failed flow goes back to an implementer. The review report gives its paths. Your approval deletes it.

## Subagents

| Subagent | Work | Default in Claude Code |
|---|---|---|
| `spec-explorer` | Explores one focus, for example the behavior, the history or the stack. Up to 3 run at the same time | haiku, high |
| `spec-analyst` | Digs deeper into the requirements or the approaches. Only when you ask | opus, medium |
| `spec-implementer` | Implements one task, test first. Also writes the optional end-to-end tests | sonnet, medium |
| `spec-e2e` | Drives the running app and proves each flow with evidence. Also reproduces a bug that no test and no command shows | haiku, high |
| `spec-reviewer` | Reviews the change on one axis: Spec or Standards | opus, medium |
| `spec-scanner` | Scans one area for weaknesses and proves each one. Only for a security scan, up to 8 at the same time | sonnet, medium |

## Security scan

```text
/sdd:spec scan this codebase for security issues
```

A scan is not a spec, and it starts only when you ask for it. It needs the `security` skill.

1. The agent maps the entries of the code and divides it into areas: 1 to 3 for a feature, up to 8 for a codebase. It asks you one time before it starts.
2. One `spec-scanner` compares each area with the checklists of `security`. It proves each weakness with a test or a command that fails now. If only the running app can show it, `spec-e2e` uses your `verify-<app>` skill.
3. A script runs each proof again and writes `.specs/scans/<date>-<scope>/report.md`. A finding with no proof is `Informational`. The end of the report says what nobody checked.

The scan stops there. The recommended diffs are not tested. To fix a finding, start a spec, for example `/sdd:spec new fix S1 of <path of the report>`. Git ignores the report, because it tells how to attack open weaknesses. The scan does not look for known CVEs of your packages: `/devsecops` recommends a tool for that.

## Files in your repository

```
.specs/<name>/
  requirements.md | bugfix.md   design.md   tasks.md     the result
  reviews/review-<n>.md         each review report, with the decision for each finding
  .flow/                        working files of an open run, not in Git
    request.md  interview.md  exploration/  options.md  diagnosis.md
    state.json                  only spec.py writes it
    approved/                   the version that you approved
    reports/  logs/  extracts/  evidence/  briefs/  brief.md
```

The review gate deletes `.flow/`. Only the three artifacts and the review reports stay. To change a finished spec, edit an artifact and run `/sdd:spec sync <name>`: the committed version is the approved one.

## Lint

```bash
python3 <plugin>/skills/spec/scripts/spec_lint.py .specs/<name>
```

It prints one finding on each line: `file:line error RULE message`. The exit code is 1 if there is an error, and an error closes the gate. It checks only the form and the links that the next step reads. It judges no style, no words and no length. [DESIGN.md](DESIGN.md) has the list of rules.

## Tests

The commands of the maintainers are in [Taskfile.yml](Taskfile.yml). They need [Task](https://taskfile.dev/docs/installation). The plugin does not.

```bash
# All unit tests
task test:all

# Lint, format, types and the plugin manifest
task check

# A small lending application with a Git history, to try the workflows
task eval:repo -- <empty folder>
```

## Limits of version 1

- It runs on one computer. It makes no commit, and has no trigger, CI or ticket tracker. [FACTORY.md](FACTORY.md) has the next steps.
- `spec.py` trusts the agent to give your exact words as the approval.
- The lease is a local file. It does not stop two computers.

[evals/](evals/README.md) has the real sessions. [DESIGN.md](DESIGN.md) has the decisions. [NOTES.md](NOTES.md) has the study of the reference specs and of each harness, and the measurements.

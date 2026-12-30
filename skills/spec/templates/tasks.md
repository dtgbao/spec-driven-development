# How to write tasks.md

Headings, numbers and JSON keys are exact, because the lint and the scripts read them.

````markdown
# Implementation Plan: <name>

## Overview

<The order of the slices and the reason, two sentences.>

## Tasks

### 1. Renew an active loan

_Requirements: 1.1, 1.2_

- [ ] 1.1 Write failing tests for the new due date (TC-1)
- [ ] 1.2 Add `renew(loan_id, today)` to `Library`
- [ ] 1.3 Return the changed loan
- [ ] 1.4* Write property tests (P1)

**Acceptance:** the due date is 14 days later.

### 2. Refuse an overdue loan

…

### 3. Keep the fee without a renewal

_Requirements: 3.1_

- [ ] 3.1 Write a test that passes before the change (TC-4)

**Acceptance:** the fee of a loan with no renewal is the same.

### 4. Check the critical flows end to end

_Requirements: 1.1, 2.1_

- [ ] 4.1* Write end-to-end tests (TC-5)

**Acceptance:** a member can renew a loan in the browser.

### 5. Verify the full suite

- [ ] 5.1 Run all tests
- [ ] 5.2 Check that the fee of other loans is the same (TC-4)

**Acceptance:** all tests pass.

### 6. Verify the renewal in the running app

_Requirements: 1.1, 2.1_

- [ ] 6.1 Drive the app with `verify-<app>` (V1, V2)

**Acceptance:** each flow shows its result in the running app.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "3"] },
    { "id": 1, "tasks": ["2"] },
    { "id": 2, "tasks": ["4"] },
    { "id": 3, "tasks": ["5"] },
    { "id": 4, "tasks": ["6"] }
  ],
  "details": {
    "1": {
      "design": ["Renew a loan"],
      "files": ["src/lending/loans.py", "tests/test_renew.py"],
      "tests": ["tests/test_renew.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_renew"
    },
    "3": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_fee_guard.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_fee_guard"
    },
    "4": {
      "kind": "e2e",
      "files": ["e2e/renew.spec.ts"],
      "verify": "<the command that runs only this end-to-end test>"
    },
    "5": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "<full test command from state.json>",
      "checks": { "lint": ["uv run ruff check"], "format": ["uv run ruff format --check"], "types": ["uv run ty check"] }
    },
    "6": {
      "kind": "verify-app",
      "files": [".claude/skills/verify-<app>/features/renew.md"]
    }
  }
}
```

## Notes

- <A constraint that applies to many tasks.>
````

## Rules

- A task is one observable behavior from the public interface to the state, with its test. It is not a layer, a file or a step.
- The title is a verb and an object in user words, eight words or less: "Place a hold on a loaned book". Do not use "and". Do not start with the verb of a code step: implement, create, add, write, set up, define, extend, update, refactor, build or modify.
- Task 1 is the thinnest path that gives the user a result. Each later task adds one behavior.
- A checkbox is one short action, as a line on a list: "Add validation: the book must be on loan". Use one checkbox for each rule.
- The first checkbox writes the failing tests. It names each test case and property in parentheses. Each ID is in one task, with one exception: the final task names the proof again.
- `Acceptance` is one sentence: what is true when the task is complete.
- Property tests are an optional step at the end of their task, with `*` after the number. They run after the required tasks, and only if the user selects them at the gate. Another test case or code is never in an optional step.
- End-to-end tests (the cases of End-to-End Tests) go in one `e2e` task just before the final task. Each of its steps is optional. The user chooses the optional steps at the gate. If the user does not select them, the task does not run. The final task does not run the end-to-end command. Leave out the task if the design has no End-to-End Tests.
- The cases of App Verification go in one `verify-app` task after the final task, alone in the last wave. It is necessary if the design has V cases, and none of its steps is optional. `spec-e2e` drives the running app. Leave out the task if the design has no App Verification.
- If the brief has a `VERIFY_SKILL` line, one `verify-skill` task comes between the final task and the `verify-app` task, alone in its wave. Its title is "Create the skill that drives the app". Its `files` has only `<folder>/SKILL.md`, and it has no `verify` command and no criterion. The main agent does it. With no such line, leave it out.
- A task can write a deployment file or a file of cloud resources. Its `verify` command checks only the files. No task creates a paid resource or changes production: write the command into Notes, and the user starts it.
- For a task that writes a CI/CD workflow, `verify` runs its lint, test and build commands, and the linter of its files, if there is one. It never runs a deployment or a release. Notes has the step of the user: the first run on the host, with one bad change that must fail.
- You can also use another short layout: a checkbox for each task, its steps below it, and one `_Requirements_` line below a step. Use one layout in one file.
- The text has only what a person reads. What the scripts need goes into `details`, with one entry for each task:
  - `design`: the headings of design.md that the implementer needs. Name the flow, such as `Renew a loan`, if the task builds most of it: the extract then has its screen, files, call tree and pseudocode, but not its test cases. Else name its functions, such as `Library.renew`. Do not name both. `Blast Radius` gives that part of each flow. `Project Files` is for the setup task. `Messages` is for a task that sends or reads one. A bugfix has no flow: name `Fix Implementation`. Do not name `User Interface`, `Files`, `Call Tree`, `Implementation` or `Test Cases`, because each flow has them. Leave it out if there is none. The extract also gets each test case and property that a step names, such as `(TC-3)`. Case and backticks do not matter. Do not name `Testing Strategy`, one of its test groups or `Correctness Properties`. The extract has the test setup already.
  - `files`: each file that the task changes or makes, tests included. The scripts reject other changes.
  - `tests`: the test files of a behavior task. Each language has its own names, so the scripts do not guess. If a file holds the code and its test, as in Rust, name it here too. A task of another kind does not need it.
  - `verify`: one command that runs only the tests of this task. Run the command form in the repository before you use it. Do not start a service in it: `spec.py` runs the `START` command of the brief first.
  - `start`: only in the setup task that makes a service, such as a database in Docker. The command starts the service and waits until it is ready: `docker compose up -d --wait db`. After the task passes, `spec.py` runs it, then before each verify command. One task at most has it. Leave it out if the repository starts the service already.
  - `kind`: leave it out for a behavior, where the test fails before the code. Use `guard` for a test that passes before the change, for unchanged behavior or the safety fact. Use `setup` for files with no behavior: a project scaffold, configuration, a migration tool, or a module that only moves. A setup task has no file limit and names no test case. Its `verify` must pass, for example a build or a test collection. Use `e2e` for the task of end-to-end tests. Use `final` for the task of the full suite: only `verify-skill` and `verify-app` can come after it. `spec.py` runs it with no agent, so it has no `files` and no step that edits a file. A change of the README goes into the task that makes the thing it describes. Use `verify-skill` for the task that creates the verify skill of a new project. Use `verify-app` for the task that drives the running app. It has no `verify` command. Its `files` can name only feature files of the verify skill: name one if the change adds or changes a feature of the feature map.
  - `checks`: only in the final task, and only if the brief has a `CHECKS_GUIDE` line. It has the check commands of each language, with one list for each kind. `spec.py` runs them one time after the full suite. A finding in a file that this spec changed stops the task. An old finding in another file does not.
- For a design with a move of code, one `setup` task moves one module with its callers and its tests. Its `verify` runs the tests of that module. A `guard` in an earlier wave covers each behavior that has no test today.
- For a `CHECKS_ADD` line, a `setup` task in the first wave adds the tools, their settings and the two hooks. In a new project, it is the task of the scaffold. Its `files` has `.agents/hooks/check_file.py` and `.agents/hooks/checks.json`, the settings of the harness and the file of the commit hook. Its extract gives the guide. If a CI file exists, the task also changes it.
- One task before the final one implements the `**Proof:**` test case. In most specs, this is a `guard` in wave 0. No other task has only tests.
- `_Requirements_` names each criterion. "All" is not permitted. In the bugfix workflow, use `_Bugfix: 1.1, 2.1_`.
- The waves give the order. A task is in a later wave than each task whose code it uses. Two tasks in one wave have no file in common.
- The graph has only top-level IDs: `"1"`, not `"1.1"` and not a title.
- Limits for one task: 5 files.
- Optional section `Notes`: a constraint that applies to many tasks.

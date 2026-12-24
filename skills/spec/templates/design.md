# How to write design.md

Headings are exact, because the lint reads them. A signature, a table or a small diagram is better than prose.

Work in this order:

1. Trace each system that the change touches: callers, readers of the same state, stored data, tests. Use `file:line`.
2. Compare the change with each signal in Principles below. Apply only the files whose signal matches.
3. Sketch two shapes that are really different: other owner of the state, or other module boundary. Two names for one shape is one shape.
   - Compare each shape with each stated rule of the repository that the change touches. See Stated rules below. A shape that breaks one is not a candidate.
4. Select the shape where each piece of state has one owner, each task has one way, and callers know least.
5. Find the one fact that makes the change safe. Select a test case that proves it with code that runs.
6. Select the seams. Use the fewest public interfaces that can show each criterion. Prefer a seam that the tests use today.

## Principles

The `PRINCIPLES` line of the brief has the folder of these files. You can read each file of `spec/principles/`: they are small. Open `design-patterns/SKILL.md` only after its signal matches, and then only the file of the selected pattern. If a file is not there, continue without it.

| Signal in the change | File | The result goes into |
|---|---|---|
| A new module, or a changed signature that another module calls | `spec/principles/modules.md` | Alternatives Considered, Components and Interfaces, Seams |
| A route, an event, a public library or an outside API | `spec/principles/contracts.md` | Components and Interfaces, Error Handling, Blast Radius, Migration and Compatibility |
| A write that a client, a queue or a job can send again | `spec/principles/retries.md` | Data Models, Error Handling, a test case |
| Conditionals on a type or a state, a subclass for each variant, or an outside class with an interface that the callers cannot use | `design-patterns/SKILL.md` | Key Decisions |

- When two sources disagree, the first in this list wins: the confirmed intent and the criteria, the `ADRS` files, the `STANDARDS` files, the stated rules, the present code, the principles.
- A principle changes how you build the change. It never adds a feature, a field or a limit that the criteria do not ask for.
- If a principle shows a gap that the criteria do not answer, it is a decision of the user.
- Write the decision, not the name of the principle.
- If a rationale cites a criterion, the text of that criterion asks for the choice. If it does not, select the simpler structure.
- Read the file of a pattern before you select it, also if you know the pattern.
- For a selected pattern, write one row in Key Decisions: the problem, the pattern, and the condition that the facts meet with its cost. Do not write the decision record of that skill. For no pattern, write nothing.

## Stated rules

A stated rule says what the app must do, or how the team must build it. Find the rules in `## Why it is so` of `exploration.md`, the `README.md`, the other docs, the commit messages and the comments near the change.

- A sentence that only tells how the present code works is not a rule.
- A measurement does not replace a rule. A shape that meets the limit of a criterion but breaks a stated rule loses, also if it is smaller.
- Compare the rule with what the shape does when it runs, not with its words. Use the facts of `exploration.md`: if one says that a shape does not give the result of the rule, that shape breaks it.
- If the rule decides between the shapes, give the rule and its source in **Reason**.
- If each shape breaks a rule, or two rules conflict, it is a decision of the user. Give the rule, its source and the cost of each shape.

````markdown
# Design Document: <name>

## Overview

<What you add, where, and what you reuse. Three sentences or less.>

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Extension basis | `loan.due + timedelta(LOAN_DAYS)` | From the due date, not from today, so no day is lost |

---

## Architecture

<One sentence: where the change is.>

```mermaid
<A sequence or a flow, when the logic has branches or more than one module.>
```

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Loans | `src/x/loans.py:40` | New method |
| Report | `src/x/report.py:8` | None. It reads `fee` |

### Alternatives Considered

#### Shape A: <name> (selected)

<signatures in a code block, with types>

#### Shape B: <name>

<signatures in a code block, with types>

**Reason:** <one or two sentences: why Shape B loses>

---

## Components and Interfaces

### `Library.renew(loan_id: int, today: date) -> Loan`

<One sentence: where it goes and what it does.>

```python
<A short body, when it is a calculation. Else leave the code block out.>
```

**Raises:** <each error, when there is one>

---

## <Topic, such as "Reservation Processing">

### <Process, such as "Processing Expired Reservations">

Before each checkout, the library ends old reservations:

1. Check if the book has a reservation
2. If `today > last_day`, end the reservation:
   - Remove the expired hold
   - If a next hold exists, reserve the book for that member
   - If the queue is empty, make the book available

<One closing sentence, only for an effect that the steps do not show.>

---

## Data Models

<One sentence, then the changed type in a code block. A comment marks the changed field.>

---

## Error Handling

| Condition | Guard | Error message |
|-----------|-------|---------------|
| Loan already returned | `loan.returned is not None` | `"loan already returned: {loan_id}"` |

---

## Testing Strategy

<One sentence: the test file and the suite that it extends. Then the setup that all cases share.>

### Seams

- **S1** (small): `<interface>`. Catches: <defects>. Misses: <defects>.
- **S2** (large): <the app in a browser, with its servers>. Framework: <Playwright>. Catches: broken wiring between the parts. Misses: the rules that S1 tests. (Optional. Only for an app with a user flow.)

### Unit Tests

Test one operation at a time through `Library` (S1):

- **TC-1**: Renew on the due date, 2026-03-15 → due date is 2026-03-29 (1.1)

### Integration Tests

Test a flow of many steps through `Library` (S1):

- **TC-2**: <Steps in plain words, with exact input> → <exact value or message> (1.2, 2.1)

### Edge Cases

Test the boundaries through `Library` (S1):

- **TC-3**: <Scenario> → <exact value or message> (2.1)
- **TC-4**: <A return with no renewal> → <the same fee as before the change> (3.1)

### End-to-End Tests

Test a critical user flow in the browser (S2):

- **TC-5**: <A user flow in plain words> → <what the user sees> (1.1, 2.1)

### App Verification

Drive the running app with `verify-<app>`:

- **V1**: <A user flow in plain words> → <what the user sees, and the side effect> (1.1, 2.1)

### Blast Radius

**Safety fact:** <one sentence that a test can prove>

**Proof:** TC-4

| Code | What can break |
|------|----------------|
| `src/x/report.py:10` | <One sentence> |

---

## Correctness Properties

### Property 1: <The rule as a sentence, such as "Due date advances by 14 days">

For any <inputs>, <result that is always true>.

**Validates: Requirements 1.1**
````

## Rules

- `Systems Touched` has only what the change edits, and what reads the changed state.
- Put `file:line` only in the tables. In sentences, use the name of the function.
- Write a test case in plain words: who does what, then `→`, then the exact value or message. Put the data that all cases share in a short list at the start of Testing Strategy. Do not write code in a test case: the lint refuses a code span with `(` or `=`. Give a call or a value a name in the shared list, and use the name.
- Add a topic part when the feature has a process, a queue or a state that changes with time. Its name is a domain word. A small feature needs none.
- Write a process as steps: one line with the trigger, then a numbered list, then bullets for the details of a step. One step is one short action.
- Write a calculation as code. Do not show one thing as code and as steps. If a topic part has the steps of a method, its part in Components has no code.
- Put each test case in the group that fits: Unit Tests, Integration Tests or Edge Cases. Leave out an empty group. The line above the list names the seam.
- A test case has one behavior. If its input needs many steps, divide it.
- Each criterion has a test case at a small or medium seam. Property tests and end-to-end tests are optional, so they do not replace it.
- A test case gives the code each input that its criterion names, for example a time zone. So the interface must take that input. If it does not, the case passes with any value and proves nothing.
- If a criterion limits the number of attempts, one case proves the number. Give one failure more than the limit, and check what is left: "the mail server fails 6 times → `MailError`, and 1 failure is left" proves a limit of 5. `MailError` alone proves nothing, because code with fewer attempts also gives it.
- If a criterion says that another system gets nothing or stays unchanged, its case has that system too and checks it: "the mail server refuses 3 times → `MailError`, and the second server has 0 mails". A case with only the first server also passes when the code uses the second one.
- Do not remove an input that a criterion names. If the design is better without it, that is a decision of the user: give the criterion IDs, and recommend to keep the input or to change those criteria.
- Get each expected value from the criterion or by hand. Do not calculate it as the code does.
- Each seam has a size. Small: one process, no I/O. Medium: localhost only, for example a test database. Large: a browser or an external service.
- Use the smallest size that catches the defect. A large seam is only for a critical user flow. Its cases go in End-to-End Tests, and only its cases go there. They run in the optional e2e task, so each criterion also has a case at a small or medium seam. Leave out End-to-End Tests if the change has no user flow.
- The large seam names its framework. If the request does not name one, it is a decision of the user, with these options:
  - Playwright (recommended): a test runner with exit codes. It runs headless.
  - e2e (`e2e-inc/e2e`): TypeScript tests for web and mobile. Its natural-language steps need a model login or key.
- App Verification is necessary if the brief has a `VERIFY` line. Else leave it out. `spec-e2e` does these cases in the running app after the full suite, as a developer who tests their own work.
  - Read each `VERIFY` skill and its `features/README.md`. Name the skill of the app that the change touches in the line above the list.
  - Write one V case for each user flow that the change adds or changes. Give the steps that a user can do, the exact data, and the result that a user can see. Name the side effect too, such as a saved row or a sent mail.
  - If the change has no visible effect, write one V case for the flow that it can break.
  - A V case has no seam and does not replace a test case.
- At a seam, use the real implementation. Then a fake (in memory), then a stub. Use a mock only for a slow or uncontrolled boundary, such as an external API. Test a rollback on the real database.
- One test case checks one result. Two results are two cases.
- Each case names its own inputs. The shared setup holds only data that all cases use.
- Add a property only if a universal rule exists: round trip, limit, order, total. Else write `**No property:** <reason>`.
- Optional sections: `Key Decisions` (more than one real choice that a reader can question, or a selected pattern), `Migration and Compatibility` (a public interface or stored data changes), `Glossary` (new terms).
- Do not write a task plan here.

## Bugfix workflow

Use these `##` parts, with `---` between them: Overview, Bug Details, Root Cause, Fix Implementation, Testing Strategy, Correctness Properties. Leave out Architecture, Components and Interfaces, Data Models and Error Handling, unless the fix changes them.

- `## Bug Details`: one short paragraph, then the defective code in a code block. A comment shows the value that goes wrong.
- `## Root Cause`: the confirmed cause of `diagnosis.md`: the line that is wrong, and why it is there. Use `git log -S` for the reason. Name each other cause that a probe proved false, in one line each. `diagnosis.md` is deleted at the end.
- `## Fix Implementation`: one sentence, then the corrected code. `### Systems Touched` and `### Alternatives Considered` go here.
  - If the bug breaks a stated rule, the fix makes the code obey that rule. It is not sufficient that the symptom goes away.

Group the test cases as `### Exploration Tests` (they fail before the fix) and `### Preservation Tests` (they pass before and after it). The safety fact covers the unchanged behavior.

- The first exploration test is the red test of `diagnosis.md`. Its file is in `.flow/repro/`.
- If the brief has a `VERIFY` line and the bug has a visible effect, V1 is `Steps` of `diagnosis.md`.

## Design-first workflow

The design is the first artifact. Put `## Introduction` before Overview: two or three sentences with the confirmed intent of intent.md. Add a short list of limits only if the reader needs it. Write `pending` in the criteria cells, and leave out the `**Validates:**` lines. The requirements phase fills them.

The `LEVEL` line of the brief selects the content. The headings stay the same.

| Part | `LEVEL high`: the systems | `LEVEL low`: the code |
|---|---|---|
| Architecture | A diagram of all systems and the data flow between them | A diagram only for a flow with branches |
| Alternatives Considered | A code block with the components and messages of each shape | A code block with the typed signatures of each shape |
| Components and Interfaces | A component table and a message table | One `###` part for each interface, with its typed signature. The algorithm of a hard part |
| Data Models | The owner of each entity, a state diagram, and what deletes each stored item | The exact type or schema: fields, types, defaults, constraints |
| Error Handling | Each system that fails or is slow, and what the user sees | Each error: its condition, its type and its message |
| Leave out | Function bodies, private names, field types | Hosting, deployment and library code that a signature makes clear |

At level high, Components and Interfaces has these two tables:

```markdown
| Component | Responsibility |
|---|---|
| Mail Worker | Sends one mail for each message |

### Messages

| Message | From | To | Data | On failure |
|---|---|---|---|---|
| `mail.due` | Daily Job | Mail Worker | Loan ID, due date | 3 attempts, then the mail is `failed` |
```

- A message is a route, a call to an outside system, an event or a job.
- `To` names a component of the component table. Put each outside system in that table too.
- `On failure` says what occurs after the last attempt.

At level low, write a body only for a calculation or an algorithm that a developer can get wrong. Do not write the full code of the feature: the tests come first.

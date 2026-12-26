# How to write design.md

Headings are exact, because the lint reads them. A design is mostly code: signatures, types and pseudocode with short comments. Write prose only for what code cannot show.

Work in this order:

1. Trace each system that the change touches: callers, readers of the same state, stored data, tests. Use `file:line`.
2. Compare the change with each signal in Principles below. Apply only the files whose signal matches. Then do Missing practices below.
3. Sketch two shapes that are really different: other owner of the state, or other module boundary. Two names for one shape is one shape.
   - Compare each shape with each stated rule of the repository that the change touches. See Stated rules below. A shape that breaks one is not a candidate.
4. Select the shape where each piece of state has one owner, each task has one way, and callers know least.
5. Find the one fact that makes the change safe. Select a test case that proves it with code that runs.
6. Obey the approach that the user selected in `ANSWERS`. See Approach and stack below.
7. Select the seams. Use the fewest public interfaces that can show each criterion. Prefer a seam that the tests use today.

## Principles

The `PRINCIPLES` line of the brief has the folder of these files. You can read each file of `spec/principles/`: they are small. Of its folder `stack/`, read only the tables of the change. Open `design-patterns/SKILL.md` and `database-design/SKILL.md` only after their signal matches. Then open only the file of the selected pattern, and only the rule files that the change touches, from the folder of the engine. If a file is not there, continue without it.

| Signal in the change | File | The result goes into |
|---|---|---|
| A new app, or a need that no library of the repository covers | `spec/principles/stack.md`, and the table of the platform in `spec/principles/stack/` | Key Decisions |
| Code on a server: a route, a service, a query, a table, a job | `spec/principles/backend.md` | File Changes, Components and Interfaces, Data Models, Migration and Compatibility |
| A new module, or a changed signature that another module calls | `spec/principles/modules.md` | Alternatives Considered, Components and Interfaces, Seams |
| A route, an event, a public library or an outside API | `spec/principles/contracts.md` | Components and Interfaces, Error Handling, Blast Radius, Migration and Compatibility |
| A write that a client, a queue or a job can send again, a call to another system, or a message after a save | `spec/principles/retries.md` | Data Models, Error Handling, a test case |
| Something that a user sees or operates: a screen, a view, a component, a window | `spec/principles/frontend.md` | User Interface, Error Handling, Testing Strategy |
| An app on a phone or a tablet, or a sync with one | `spec/principles/mobile.md` | User Interface, Data Models, Error Handling |
| A desktop app: its windows, its files, its updates | `spec/principles/desktop.md` | User Interface, Components and Interfaces, Error Handling |
| A new or changed table, key, index, query or access rule in an SQL database | `database-design/SKILL.md` | Data Models, Migration and Compatibility, Key Decisions |
| Conditionals on a type or a state, a subclass for each variant, or an outside class with an interface that the callers cannot use | `design-patterns/SKILL.md` | Key Decisions |

- When two sources disagree, the first in this list wins: the agreed understanding and the criteria, the `ADRS` files, the `STANDARDS` files, the stated rules, the present code, the principles.
- A principle changes how you build the change. It never adds a feature, a field or a limit that the criteria do not ask for.
- If a principle shows a gap that the criteria do not answer, it is a decision of the user.
- Write the decision, not the name of the principle.
- If a rationale cites a criterion, the text of that criterion asks for the choice. If it does not, select the simpler structure.
- Read the file of a pattern before you select it, also if you know the pattern.
- For a selected pattern, write one row in Key Decisions: the problem, the pattern, and the condition that the facts meet with its cost. Do not write the decision record of that skill. For no pattern, write nothing.
- For a table, Data Models has its SQL, or the model of the library that the repository uses, with the keys, the constraints and the indexes. A comment on each index names its query.

## Missing practices

A request rarely names an outbox, a migration or a request cache. The author must see that it is absent. For each rule of an opened file that the change needs and the repository does not have, select one:

| Case | Do |
|---|---|
| A criterion is false without it after a crash, a second request, a slow answer or a release | Add it to the design, with a row in Key Decisions and a test case |
| It helps, but no criterion needs it now | Do not build it. Write a row in Key Decisions: "Not now: outbox", and the fact that would make it necessary |
| It changes what the user pays, runs or sees | It is a decision of the user |

- Write "Not now" only for a practice that a reviewer would ask about. Three rows are the most.
- Name the library that gives the practice, not only the practice.

## Approach and stack

The user selected the approach and its new parts before this phase. The answer is the last `Approach` of the `ANSWERS` file. If two answers are about one part, the last one wins.

- A `FOLDERS` line has the top folders that the user selected, and `ANSWERS` has the tree. The file tree uses only them, `docs/` and the hidden folders of tools.
- The approach is the frame. The two shapes of step 3 are two ways to build it, not two other approaches.
- If the approach cannot satisfy a criterion or a stated rule, stop. It is a decision of the user.
- Write one row in Key Decisions for each new library or server: the need, the choice with its version, and the reason with the rejected alternative.
- Do not add a library or a server that the answer and the repository do not have. If the design needs one more, it is a decision of the user.
- Do not build by hand what a selected library does.
- If the answer adds no new part, use what the repository has.
- If the brief has an `OPTIONS` line, obey the practices of each selected option.
- If the user kept a part that has signs, follow the present code. Write one row in Key Decisions: the part that stays, the refused option, and the reason and the signs. This row can become an ADR, so the next spec does not ask again.
- If the user selected a new part only for this feature, write one row for the move: the old part, what stays on it, and what must move before it goes away. Do not move the old code. If no caller stays on the old part, the answer leaves dead code: that is a decision of the user.
- If the user selected to move everything, File Changes deletes the old part.

## Stated rules

A stated rule says what the app must do, or how the team must build it. Find the rules in `## Why it is so` of the files in `.flow/exploration/`, the `README.md`, the other docs, the commit messages and the comments near the change.

- A sentence that only tells how the present code works is not a rule.
- A measurement does not replace a rule. A shape that meets the limit of a criterion but breaks a stated rule loses, also if it is smaller.
- Compare the rule with what the shape does when it runs, not with its words. Use the facts of `.flow/exploration/`: if one says that a shape does not give the result of the rule, that shape breaks it.
- If the rule decides between the shapes, give the rule and its source in **Reason**.
- If each shape breaks a rule, or two rules conflict, it is a decision of the user. Give the rule, its source and the cost of each shape.

## Level

The `LEVEL` line of the brief selects the content. The headings stay the same. `low` is the default. The user selects `high` for a design of systems. If the brief has no `LEVEL` line, keep the level of the draft.

| Part | `LEVEL low`: the code | `LEVEL high`: the systems |
|---|---|---|
| Architecture | File Changes, or Folder Structure if each file is new. A diagram only for a flow with branches or more than one process | No file tree. A diagram of all systems and the data flow between them |
| Alternatives Considered | A code block with the typed signatures of each shape | A code block with the components and messages of each shape |
| Components and Interfaces | One `###` part for each interface: its typed signature, and pseudocode if it has branches or an order of work | A component table and a message table |
| Topic parts | Pseudocode of the process | The states, and who moves them |
| User Interface | The parts of `user-interface.md` | User Flow, Component Tree, State, and the errors and tests |
| Data Models | The exact type or schema: fields, types, defaults, constraints | The owner of each entity, a state diagram, and what deletes each stored item |
| Error Handling | Each error: its condition, its type with its base class, its code and its message | Each system that fails or is slow, and what the user sees |
| Leave out | Hosting, deployment, and code that a signature makes clear | Function bodies, private names, field types |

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

## Show it as code

At level low, select the smallest view that shows the point:

| To show | Write |
|---|---|
| An order of work, branches, retries, a race | Pseudocode, with one comment for each step |
| Calls through more than one module | A call tree: one call on each line, indented below its caller |
| A change of code, a tree or a flow that exists | A `diff` block with only the lines around the change. `+` is new, `-` is removed, and `!` is a changed file |
| An interface | Its typed signature in the language of the repository |
| Stored data, a message, an answer of a route | The exact type, schema or JSON. A comment gives the constraint |
| Three or more parties that talk to each other | A Mermaid sequence |
| Choices, errors, who reads a state | A table |

- Use the language of the repository and the real names of the design. For the rest, use plain pseudocode.
- A comment gives a reason, a criterion or a failure. It does not repeat its line. It has 15 words or less.
- Show each save, outside call and delete in its order. A stop between two of them is a case that the design must survive.
- Each function, route, status and error in a code block is defined in the design or in the repository.
- Leave out imports, logs, wiring and the setup of a library. The tests come first, so this is the shape of the code and not the final file.
- If a result depends on a library or a tool, run that code first. If you did not run it, write the rule as a comment and not as finished code.
- Show one thing one time. If a topic part has the pseudocode of a method, its part in Components has only the signature.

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

### File Changes

```diff
 src/x/
!├── loans.py               # Library.renew, and Loan.renewals
+├── renewals.py            # the route
 └── storage/
+    └── 004_renewals.sql   # the new column
 tests/
+└── test_renew.py
```

### Folder Structure

<In place of File Changes, only when each file is new.>

```text
src/assets/
├── api.py                 # the routes
└── media/
    └── check.py           # check_content
tests/
└── test_upload.py
```

### Call Tree

<Only when an existing flow changes through two or more modules.>

```diff
 POST /loans/{loan_id}/returns
   Library.return_book
-    late_fee
+    fees.for_loan
+      late_fee
     Loan.close
```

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
def renew(self, loan_id: int, today: date) -> Loan:
    loan = self.loan(loan_id)                 # LoanError if the id is unknown
    if loan.returned is not None:             # 2.1
        raise LoanError(f"loan already returned: {loan_id}")
    loan.due += timedelta(days=LOAN_DAYS)     # from the due date, so no day is lost
    return loan
```

### `POST /loans/{loan_id}/renewals`

```python
async def renew_loan(loan_id: int, user: User) -> LoanOut:
    if not library.owns(user.id, loan_id):    # same answer as an unknown id
        raise NotFound
    return LoanOut.of(library.renew(loan_id, clock.today()))
```

| Status | When |
|--------|------|
| 200 | `LoanOut` with the new due date |
| 404 | The id is unknown, or the loan is of another member |
| 409 | `LoanError`, with its message |

---

## <Topic, such as "Reservation Processing">

### <Process, such as "Processing Expired Reservations">

Before each checkout, the library ends old reservations.

```python
def end_reservation(self, isbn: str, today: date) -> None:
    held = self.reservations.get(isbn)
    if held is None or today <= held.last_day:   # the last day still counts
        return
    self.holds[isbn].remove(held.hold)
    if self.holds[isbn]:
        self.reserve(isbn, self.holds[isbn][0], today)
    else:
        del self.reservations[isbn]              # the book is available again
```

<One closing sentence, only for an effect that the code does not show.>

---

## User Interface

<Only for a change that a user sees or operates. `user-interface.md` has the form of this part.>

---

## Data Models

```python
@dataclass
class Loan:
    due: date
    renewals: int = 0    # new. Only `Library` writes it
```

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

- `File Changes` is one file tree in a `diff` block, with each file that the change adds (`+`), removes (`-`) or edits (`!`), also the tests. A comment gives the task of the file or the change. Show a folder that stays only if a changed file is in it.
- If each file is new, the heading is `### Folder Structure`. The tree is a `text` block with no signs, because a `+` on each line tells nothing. A design has one of the two headings.
- Code that only reads the changed state does not change, so it goes into the table of Blast Radius.
- `Call Tree` has only the calls near the change. Leave it out for a new flow: Components and Interfaces shows it.
- Put `file:line` only in the tables. In sentences, use the name of the function.
- Write a test case in plain words: who does what, then `→`, then the exact value or message. Put the data that all cases share in a short list at the start of Testing Strategy. Do not write code in a test case: the lint refuses a code span with `(` or `=`. Give a call or a value a name in the shared list, and use the name.
- Add a topic part when the feature has a process, a queue or a state that changes with time. Its name is a domain word. A small feature needs none.
- Write a process and a calculation as code: one line with the trigger, then the code block. Do not write the steps as a list.
- A route is one `###` part with its method and path. Give the pseudocode of the handler, then its statuses.
- For a change that a user sees or operates, read `user-interface.md` in the folder of this file. Then write `## User Interface`, `### User Interface Errors` in Error Handling and `### User Interface Tests` in Testing Strategy. Leave the three parts out for all other changes.
- Put each test case in the group that fits: Unit Tests, Integration Tests, Edge Cases or User Interface Tests. Leave out an empty group. The line above the list names the seam.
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
- For a `CHECKS_ADD` line, read the `CHECKS_GUIDE` file. File Changes then has the settings, the hook before a commit and the hook of the agent. Key Decisions names each tool with the reason of the user. Do not change a tool that a `CHECKS` line names.
- App Verification is necessary if the brief has a `VERIFY` line. Else leave it out. `spec-e2e` does these cases in the running app after the full suite, as a developer who tests their own work.
  - A `VERIFY_SKILL` line says that the skill does not exist yet: a task of this plan creates it. Then write a V case for each main flow, and skip the next step.
  - Read each `VERIFY` skill and its `features/README.md`. Name the skill of the app that the change touches in the line above the list.
  - Write one V case for each user flow that the change adds or changes. Each `Flow` of `Ready when` in `requirements.md` has a V case, with a `Typical input`. Give the steps that a user can do, the exact data, and the result that a user can see. Name the side effect too, such as a saved row or a sent mail.
  - If the change has no visible effect, write one V case for the flow that it can break.
  - A V case has no seam and does not replace a test case.
- At a seam, use the real implementation. Then a fake (in memory), then a stub. Use a mock only for a slow or uncontrolled boundary, such as an external API. Test a rollback on the real database.
- One test case checks one result. Two results are two cases.
- Each `Typical input` of `Ready when` in `requirements.md` is the input of at least one test case. Use the example file of the user, if there is one.
- Each case names its own inputs. The shared setup holds only data that all cases use.
- Add a property only if a universal rule exists: round trip, limit, order, total. Else write `**No property:** <reason>`.
- Optional sections: `Key Decisions` (more than one real choice that a reader can question, a selected pattern, or a practice that you left out), `Migration and Compatibility` (a public interface or stored data changes), `Glossary` (new terms).
- Do not write a task plan here.

## Bugfix workflow

Use these `##` parts, with `---` between them: Overview, Bug Details, Root Cause, Fix Implementation, Testing Strategy, Correctness Properties. Leave out Architecture, Components and Interfaces, Data Models and Error Handling, unless the fix changes them.

- `## Bug Details`: one sentence, then the defective code in a code block. A comment shows the value that goes wrong.
- `## Root Cause`: the confirmed cause of `diagnosis.md`: the line that is wrong, and why it is there. Use `git log -S` for the reason. Name each other cause that a probe proved false, in one line each. `diagnosis.md` is deleted at the end.
- `## Fix Implementation`: one sentence, then the fix as a `diff` block. The first lines name the file: `--- a/<path>` and `+++ b/<path>`. A comment gives the reason. `### Alternatives Considered` goes here. There is no File Changes.
  - If the bug breaks a stated rule, the fix makes the code obey that rule. It is not sufficient that the symptom goes away.

Group the test cases as `### Exploration Tests` (they fail before the fix) and `### Preservation Tests` (they pass before and after it). The safety fact covers the unchanged behavior.

- The first exploration test is the red test of `diagnosis.md`. Its file is in `.flow/repro/`.
- If the brief has a `VERIFY` line and the bug has a visible effect, V1 is `Steps` of `diagnosis.md`.

## Design-first workflow

The design is the first artifact. Put `## Introduction` before Overview: two or three sentences with the last `Understanding` of `interview.md`. Add a short list of limits only if the reader needs it. Write `pending` in the criteria cells, and leave out the `**Validates:**` lines. The requirements phase fills them. The user selected the level.

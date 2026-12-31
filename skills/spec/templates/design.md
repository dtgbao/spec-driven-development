# How to write design.md

Headings are exact, because the lint reads them. A design goes from high to low: the systems, the flows, the shared data, then one part for each flow. A flow has all that it needs: its screen, files, call tree, pseudocode and test cases. Write prose only for what code cannot show.

Work in this order:

1. Trace each system that the change touches: callers, readers of the same state, stored data, tests. Use `file:line`.
2. Compare the change with each signal in Principles below. Apply only the files whose signal matches. Then do Missing practices below.
3. Sketch two shapes that are really different: other owner of the state, or other module boundary. Two names for one shape is one shape.
   - Compare each shape with each stated rule of the repository that the change touches. See Stated rules below. A shape that breaks one is not a candidate.
4. Select the shape where each piece of state has one owner, each task has one way, and callers know least.
5. Find the one fact that makes the change safe. Select a test case that proves it with code that runs.
6. Obey the approach and the design approach that the user selected in `ANSWERS`. See Approach and stack, and Design approach below.
7. Name the flows. See Flows below.
8. Select the seams. Use the fewest public interfaces that can show each criterion. Prefer a seam that the tests use today.
9. After you write the design, go through the criteria one time. Find the line of code that decides each one, and check that its comment has the number. A criterion that no line decides needs only its test case: a text on the screen, or "stays unchanged".
10. If the change has logs, follow each failure in the pseudocode to its end, for each kind of item: a returned error, the last attempt, a save that fails. If it ends with no log, add the log. Write it before a save that can also fail. If code logs an error and passes it on, and its caller logs it again, keep only one error log. That log has the ID of the item and the last error itself, such as its status or a timeout. "Attempts used" is not a cause. If a library or the framework writes the log, name it in a comment. Then check that each log has the correlation ID, and that each question of the operator has a log.

## Principles

The `PRINCIPLES` line of the brief has the folder of these files. You can read each file of `spec/principles/`: they are small. The other files of the table are skills. Their tables and options are examples of a method, not a limit. Open the `SKILL.md` of a skill only after its signal matches. Then open only the files that the change needs: the table of its platform, the overview and the file of the selected design approach, the file of the selected pattern, or the rule files of the engine. If a file is not there, or it has nothing for this platform, continue with the official docs and `OPTIONS`.

| Signal in the change | File | The result goes into |
|---|---|---|
| A new app, or a need that no library of the repository covers | `tech-stack/SKILL.md`, and its table of the platform | Key Decisions |
| A new app, or another structure of the code | `design-approaches/SKILL.md`, and the file of the selected option | Design Approach, Files |
| Code on a server: a route, a service, a query, a table, a job | `spec/principles/backend.md` | Files, Implementation, Data Models, Migration and Compatibility |
| A new module, or a changed signature that another module calls | `spec/principles/modules.md` | Alternatives Considered, Implementation, Test Cases |
| A route, an event, a public library or an outside API | `spec/principles/contracts.md` | Implementation, Blast Radius, Migration and Compatibility |
| A write that a client, a queue or a job can send again, a call to another system, or a message after a save | `spec/principles/retries.md` | Data Models, Implementation, a test case |
| A new or changed route, event, job or start of a process, or a call to an outside system, on each platform | `spec/principles/observability.md` | Implementation, Key Decisions, a test case |
| The app has metrics, or the user asks for them | `spec/principles/metrics.md` | Implementation, Key Decisions |
| The app has traces, or the user asks for them | `spec/principles/tracing.md` | Implementation, Key Decisions |
| A screen, a view, a component or a window | `spec/principles/frontend.md` | User Interface, Call Tree, Test Cases |
| An app on a phone or a tablet, or a sync with one | `spec/principles/mobile.md` | User Interface, Data Models, Implementation |
| A desktop app: its windows, its files, its updates | `spec/principles/desktop.md` | User Interface, Implementation |
| A new or changed table, key, index, query or access rule in an SQL database | `database-design/SKILL.md` | Data Models, Migration and Compatibility, Key Decisions |
| A route, a login, user input, a file, a secret, private data, cryptography, a certificate, a package, a container, a cloud resource, native code, firmware, a mobile app, an MCP server or a call to a language model | `security/SKILL.md`, and the file of each topic that matches | Key Decisions, Implementation, Test Cases |
| A CI/CD workflow, a Dockerfile, a cloud resource, a deployment, or a scan | `devsecops/SKILL.md`, and the file of each topic that matches | Key Decisions, Files |
| Conditionals on a type or a state, a subclass for each variant, or an outside class with an interface that the callers cannot use | `design-patterns/SKILL.md` | Key Decisions |

- When two sources disagree, the first in this list wins: the agreed understanding and the criteria, the design approach that the user selected, the `SYSTEM` file, the `ADRS` files, the `STANDARDS` files, the stated rules, the present code, the principles.
- A principle changes how you build the change. It never adds a feature, a field or a limit that the criteria do not ask for. The logs are the one exception. See Logs below. Metrics and traces are not.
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

## Logs

If the signal of `observability.md` matches, the design has the logs of that file. No criterion must ask for them, and "Not now" is not permitted. Only the user can remove them, in their own words. Then Key Decisions has a row "No logs" with these words.

- Log only what the change adds or edits. Code that the change does not touch keeps its logs.
- Before the pseudocode of a flow, name 2 to 4 questions of the person who operates it. Each one becomes the comment of a log.
- Write each log in the pseudocode, at its real place, in the form of the logger of the repository. Show the event name, each field and the message:

  ```typescript
  // why did a member get no mail?
  log.error({ event: 'mail_failed', loanId: loan.id, provider: 'smtp', attempt, durationMs, errorCode }, 'mail failed');
  ```

- `log` is the logger of the run. It adds the correlation ID and the trigger to each line. `observability.md` has the complete example with its output. A design shows only the function with its log.
- Show how the correlation ID goes from a request to its job: a field of the message, or a header.
- If the framework writes the end of each run, no pseudocode shows that line.
- If the app has no logger with fields, or no correlation ID, the first flow that logs adds it. Use the logger of the language or the framework. On a device, the log of the system is sufficient. A library that the user did not select is a decision of the user. Key Decisions has one row for the logger and its setup, and the tree has its file.
- A log gets a test case only if it is the sole sign of a failure, such as a job that fails at night. The case cites the criterion of that failure. If no criterion has the failure, it is a decision of the user.

## Approach and stack

The user selected the approach and its new parts before this phase. The answer is the last `Approach` of the `ANSWERS` file. If two answers are about one part, the last one wins.

- The approach is the frame. The two shapes of step 3 are two ways to build it, not two other approaches.
- If the approach cannot satisfy a criterion or a stated rule, stop. It is a decision of the user.
- Write one row in Key Decisions for each new library or server: the need, the choice with its version, and the reason with the rejected alternative.
- Do not add a library or a server that the answer and the repository do not have. If the design needs one more, it is a decision of the user.
- Do not build by hand what a selected library does.
- If the answer adds no new part, use what the repository has.
- If the brief has an `OPTIONS` line, obey the practices of each selected option.
- If the user kept a part that has signs, follow the present code. Write one row in Key Decisions: the part that stays, the refused option, and the reason and the signs. This row can become an ADR, so the next spec does not ask again.
- If the user selected a new part only for this feature, write one row for the move: the old part, what stays on it, and what must move before it goes away. Do not move the old code. If no caller stays on the old part, the answer leaves dead code: that is a decision of the user.
- If the user selected to move everything, `### Files` of the flow deletes the old part.

## Design approach

The design approach says where the rules live, what each folder holds and what it can import. `### Design Approach` is the first part of Architecture, before Flows, and each flow obeys it.

**The brief has a `DESIGN_APPROACH` line:** the user selected it. The section has these parts:

1. For each app, the line `**<App>:** <name>`, with the exact names of the brief. The app starts with a capital letter: `Server`, `Web`. Below it, one list item for each reason: `**Why:**` one time, and `**Rejected:**` for each other option that the user saw.
2. The flow diagram in a `text` block, with the real names of this design.
3. The selected tree of `ANSWERS` in a `text` block. A `FOLDERS` line has its top folders. A new file goes only into a folder of the tree, `docs/` or a hidden folder of a tool. A folder with nothing below it in the tree is free: add what the design needs.
4. The table `| Folder | Holds | Can import |`, from "Can import" in the file of the option. For more than one app, write the path from the root.

The part "Code" of that file is a full example. Follow its places for the rules, the steps and the commit, and use its file names as the pattern. Never copy its order use case. The selected libraries win over the ones of the example.

**No such line:** the code has its design approach already. Write one or two sentences: its name, and the direction of the calls with real names. Take it from `.flow/exploration/architecture.md`. If the code follows none, say what the modules near the change do. Ask no question.

In each flow:

- `### Files` puts each new file into the folder that holds its kind of code.
- `### Call Tree` goes through the layers in the order of the diagram. No call skips a layer or goes back.
- `### Implementation` has each rule in the place that the design approach names. A route or a screen repeats no rule.

For a `MOVE` line, the code moves to the selected structure:

- `modules`: move only the modules of the request. Name what stays in the old structure in one sentence below the table. `all`: move each module.
- The behavior stays the same. A module that only moves is one flow. Its trigger is the public interface that its callers use, and its Implementation has only the signatures that change.
- `### Files` shows the old path with `-` and the new one with `+`. Blast Radius has each caller whose import changes.
- The cases are the behavior of today. They pass before and after the move.

For a new server that saves data, write one row `Commit` in Key Decisions: the service commits, or the commit is request-scoped, with the reason of the user. In DDD + Hexagonal, the use case commits through a port. With a request-scoped commit, an event or a job goes through an outbox table in the same transaction. A worker and a command open their own transaction. This row is a candidate for an ADR, and so is the design approach. Do not repeat the design approach in Key Decisions.

## Stated rules

A stated rule says what the app must do, or how the team must build it. Find the rules in `## Why it is so` of the files in `.flow/exploration/`, the `README.md`, the other docs, the commit messages and the comments near the change.

- A sentence that only tells how the present code works is not a rule.
- A measurement does not replace a rule. A shape that meets the limit of a criterion but breaks a stated rule loses, also if it is smaller.
- Compare the rule with what the shape does when it runs, not with its words. Use the facts of `.flow/exploration/`: if one says that a shape does not give the result of the rule, that shape breaks it.
- If the rule decides between the shapes, give the rule and its source in **Reason**.
- If each shape breaks a rule, or two rules conflict, it is a decision of the user. Give the rule, its source and the cost of each shape.

## Flows

A flow is one path of data from its trigger to its last effect. A trigger is a route, a command, an event, a job, the start of the app, or a call of a public function.

- Two triggers are two flows. The branches and the errors of one trigger are one flow. A small change has one flow.
- A process, a queue or a state that changes with time has its own trigger, so it is a flow.
- The name is a verb and its object, in the words of the user: "Renew a loan". It has no number and no word "Flow".
- `### Flows` has one row for each flow, with the main flow first. Each row has a `##` part with the same name, in the same order.
- Each part has these `###` parts, in this order:

| Part | Necessary | Shows |
|---|---|---|
| User Interface | The app has a screen, also a terminal app that fills the screen | The screen, its components, and what the user sees in each wait and failure |
| Files | Yes | The file tree |
| Call Tree | Yes | The run from the trigger to each saved change, and back |
| Implementation | Yes | The signature and the pseudocode of each new or changed function |
| Test Cases | Yes | The cases of this flow, with their seams |
| Blast Radius | Other code reads what the flow changes | What can break, and the proof that it does not |

- An error is in the flow that raises it: its type and message in the pseudocode, its status in the table of the route, and its form on the screen in User Interface. A new error class has its own `####` part with its base class.
- Show shared code one time. The first flow that calls a function has its pseudocode. In a later call tree, the call ends with `→ <flow>`, for example `Library.renew(loan_id, today) → Renew a loan`.
- A file that two flows change is in the tree of each one. Its comment names the part that this flow changes.
- A file that belongs to no flow goes into `### Project Files`. Leave the part out if there is none.
- If the change adds or changes a CI/CD workflow, a table below the tree of Project Files has one row for each job. The user then sees at the gate what stops a merge, and what each job can do.

## Content

The brief names one more template for a bugfix and for design-first. It changes the parts below.

| Part | Content |
|---|---|
| Architecture | Design Approach. The Flows table. A diagram of the systems, if there are two or more flows or processes. Its edges name the flows. `### Messages`, if two or more processes or outside systems talk to each other |
| Alternatives Considered | A code block with the typed signatures of each shape |
| Data Models | Optional. Only stored data that changes, and types that two or more flows use. The exact type or schema: fields, types, defaults, constraints. A Mermaid state diagram, if a stored item has states, with what deletes the item |
| A part for each flow | The parts of the table in Flows above |
| Leave out | Code that a signature makes clear. Hosting and deployment, unless a criterion or the `SYSTEM` file asks for their files. These files are in Project Files |

`### Messages` comes after Flows. It has one row for each event, job and call to an outside system. A route is a flow, so it has no row here. `From` and `To` name the parts of the diagram. `On failure` says what occurs after the last attempt:

```markdown
### Messages

| Message | From | To | Data | On failure |
|---|---|---|---|---|
| `mail.due` | Daily job | Mail worker | Loan ID, due date | 3 attempts, then the mail is `failed` |
```

## Show it as code

Select the smallest view that shows the point:

| To show | Write |
|---|---|
| An order of work, branches, retries, a race | Pseudocode, with one comment for each step |
| The run-time flow through functions and modules | A call tree: one call on each line, below its caller, with no comments |
| A change of code, a tree or a flow that exists | A `diff` block with only the lines around the change. `+` is new, `-` is removed, and `!` is a changed file |
| An interface | Its typed signature in the language of the repository |
| Stored data, a message, an answer of a route | The exact type, schema or JSON. A comment gives the constraint |
| Three or more parties that talk to each other | A Mermaid sequence. Use commas in its text, because a semicolon ends the statement and breaks the diagram |
| Choices, errors, who reads a state | A table |

- Use the language of the repository and the real names of the design. For the rest, use plain pseudocode.
- A comment gives a reason or a failure. It does not repeat its line. It has 15 words or less.
- A file tree has each folder on its own line, with its files below it, as deep as the folders are. An entry is one name and never a path: `models/`, then `asset.py` below it, not `models/asset.py`. Only a top folder can be a path, such as `src/x/`. Each comment is on the line of its file, and the comments start in one column.
- The steps of a script go in a `bash` block, not in a tree. Each step has its comment above it, and an empty line before that comment.
- A criterion is the suffix of the comment: `# from the due date, so no day is lost (1.1)`. A comment never starts with it. It is on the line that decides the criterion, also if Data Models or a test case has the same number.
- Show each save, outside call and delete in its order. A stop between two of them is a case that the design must survive.
- Each function, route, status and error in a code block is defined in the design or in the repository.
- Leave out imports, wiring and the setup of a library. The tests come first, so this is the shape of the code and not the final file.
- If a result depends on a library or a tool, run that code first. If you did not run it, write the rule as a comment and not as finished code.
- Show one thing one time.

````markdown
# Design Document: <name>

## Overview

<What you add, where, and what you reuse. Three sentences or less.>

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Extension basis | `loan.due + timedelta(LOAN_DAYS)` | From the due date, not from today, so no day is lost |
| Logger | `logging` with a JSON formatter in `src/x/log.py` | Python has it. With no formatter, it drops the fields of `extra` |

---

## Architecture

<One sentence: where the change is.>

```mermaid
flowchart LR
    Desk -- renew --> Library
    Desk -- check out --> Library
    Library --> DB[("SQLite")]
```

### Design Approach

**Server:** Layered

- **Why:** the rules are few and simple.
- **Rejected:** Vertical slice, because all flows share the rules of a loan.
- **Rejected:** DDD + Hexagonal, because no rule needs a port.

**Web:** Feature folders + query cache

- **Why:** the screens show data of the server.
- **Rejected:** By type, because each change touches every folder.

```text
screen -> hook -> api file -> route
route -> Library (rules) -> LoanStore -> SQLite
```

```text
src/x/
├── loans.py     # the rules
├── renewals.py  # the route
└── storage/     # the queries and the migrations
web/src/
└── features/    # one folder for each feature
tests/
```

| Folder | Holds | Can import |
|--------|-------|------------|
| `src/x/` | The routes, and `Library` with each rule | `storage/` |
| `src/x/storage/` | Each query | Nothing of the app |
| `web/src/features/<feature>/` | The screens, hooks and calls of one feature | Never another feature |

### Flows

| Flow | Trigger | Data in | Data out |
|------|---------|---------|----------|
| Renew a loan | `POST /loans/{loan_id}/renewals` | Loan ID, user | The loan with its new due date |
| End an expired reservation | Each checkout | ISBN, today | The next reservation, or a free book |

### Project Files

<Only for files that belong to no flow: a scaffold, lint settings, a hook.>

```text
compose.yaml           # PostgreSQL on port 5432
lefthook.yml           # the hook before a commit
start.sh               # builds and starts the app
server/
├── pyproject.toml     # libraries, lint, types
└── alembic.ini
web/
├── package.json       # libraries, scripts
└── vite.config.ts     # sends /api to the server
```

<Only for a new or changed CI/CD workflow:>

| Job | Starts on | Runs | Needs | Rights and secrets | Stops the merge |
|---|---|---|---|---|---|
| `test` | Each pull request | `./test.sh`, with PostgreSQL | — | Read the code. No secret | Yes |
| `deploy` | Each merge to `main` | `./deploy.sh` | `test` | A login to the cloud for minutes | No. A person approves it |

`start.sh` runs these steps in order:

```bash
# PostgreSQL
docker compose up -d --wait

# the tables
uv run alembic upgrade head
```

### Alternatives Considered

#### Shape A: <name> (selected)

<signatures in a code block, with types>

#### Shape B: <name>

<signatures in a code block, with types>

**Reason:** <one or two sentences: why Shape B loses>

---

## Data Models

<Only stored data that changes, and types that two or more flows use. Else leave it out.>

```python
@dataclass
class Loan:
    due: date
    renewals: int = 0  # new. Only `Library` writes it
```

---

## Renew a loan

<One sentence: who starts it, and what is true at the end.>

### User Interface

<Only for an app with a screen. `user-interface.md` has the form.>

### Files

```diff
 src/x/
!├── loans.py              # Library.renew, Loan.renewals
+├── log.py                # one JSON object for each line, with the correlation ID
+├── renewals.py           # the route
 └── storage/
+    └── 004_renewals.sql  # the new column
 tests/
+└── test_renew.py
```

### Call Tree

```diff
+POST /loans/{loan_id}/renewals
 ├── Library.owns(user_id, loan_id)
+└── Library.renew(loan_id, today) -> Loan
     ├── Library.loan(loan_id) -> Loan
+    ├── refuse a returned loan
     └── LoanStore.save(loan)
```

### Implementation

#### `POST /loans/{loan_id}/renewals`

```python
async def renew_loan(loan_id: int, user: User) -> LoanOut:
    if not library.owns(user.id, loan_id):
        # same answer as an unknown id (2.2)
        raise NotFound
    return LoanOut.of(library.renew(loan_id, clock.today()))
```

| Status | When |
|--------|------|
| 200 | `LoanOut` with the new due date |
| 404 | The id is unknown, or the loan is of another member |
| 409 | `loan already returned: {loan_id}` |

#### `Library.renew(loan_id: int, today: date) -> Loan`

```python
def renew(self, loan_id: int, today: date) -> Loan:
    loan = self.loan(loan_id)
    if loan.returned is not None:
        # before a write (2.1)
        raise LoanError(f"loan already returned: {loan_id}")
    # from the due date, so no day is lost (1.1)
    loan.due += timedelta(days=LOAN_DAYS)
    self.store.save(loan)
    # which loans get more time?
    log.info("loan renewed", extra={
        "event": "loan_renewed",
        "loan_id": loan_id,
        "due": loan.due.isoformat(),
    })
    return loan
```

### Test Cases

<The suite that the tests extend. Then the data that the cases of this flow share.>

#### Unit Tests

Test one operation at a time through `Library` (small):

- **TC-1**: Renew on the due date, 2026-03-15 → due date is 2026-03-29 (1.1)

#### Integration Tests

Test with a test database, through the routes (medium):

- **TC-2**: <Steps in plain words, with exact input> → <exact value or message> (1.2, 2.2)

#### Edge Cases

Test the boundaries through `Library` (small):

- **TC-3**: <Scenario> → <exact value or message> (2.1)
- **TC-4**: <A return with no renewal> → <the same fee as before the change> (1.3)

#### End-to-End Tests

Test in the framework Playwright, through the browser (large):

- **TC-5**: <A user flow in plain words> → <what the user sees> (1.1, 2.1)

#### App Verification

Drive the running app with `verify-<app>`:

- **V1**: <A user flow in plain words> → <what the user sees, and the side effect> (1.1, 2.1)

### Blast Radius

**Safety fact:** <one sentence that a test can prove>

**Proof:** TC-4

| Code | What can break |
|------|----------------|
| `src/x/report.py:10` | <One sentence> |

---

## End an expired reservation

Before each checkout, the library ends a reservation that is too old.

### Files

```diff
 src/x/
!└── loans.py  # Library.end_reservation
 tests/
+└── test_reservations.py
```

### Call Tree

```diff
 POST /loans
 └── Library.checkout(isbn, today)
+    ├── end_reservation(isbn, today)
     │   └── reserve(isbn, hold, today)
     └── LoanStore.save(loan)
```

### Implementation

#### `Library.end_reservation(isbn: str, today: date) -> None`

```python
def end_reservation(self, isbn: str, today: date) -> None:
    held = self.reservations.get(isbn)
    # the last day still counts (3.1)
    if held is None or today <= held.last_day:
        return
    self.holds[isbn].remove(held.hold)
    if self.holds[isbn]:
        # the next member gets the book (3.2)
        self.reserve(isbn, self.holds[isbn][0], today)
    else:
        # the book is available again (3.3)
        del self.reservations[isbn]
```

### Test Cases

#### Edge Cases

Test the last day of a reservation through `Library` (small):

- **TC-6**: <A checkout on the last day> → <exact value or message> (3.1)

---

## Correctness Properties

### Property 1: <The rule as a sentence, such as "Due date advances by 14 days">

For any <inputs>, <result that is always true>.

**Validates: Requirements 1.1**
````

## Rules

- `### Files` is one file tree in a `diff` block, with each file that the flow adds (`+`), removes (`-`) or edits (`!`), also the tests. A comment gives the task of the file or the change. Show a folder that stays only if a changed file is in it.
- If each file of a tree is new, the tree is a `text` block with no signs, because a `+` on each line tells nothing.
- Code that only reads the changed state does not change, so it goes into the table of Blast Radius.
- `### Call Tree` starts at the trigger. The lines are in the order of the run, from top to bottom.
  - If a screen starts the flow, the first line is the component that the user operates, then `on(<event>)`. `user-interface.md` has the rules.
  - If the flow goes through more than one process, write one code block for each. A bold label above it names the process: `**Server:** from the request to the saved loan.` The call that leaves a block ends with `→ Server`.
  - Go down to each save, outside call and delete. Stop at a function that exists and does not change.
  - `+` is a new call, `-` is a removed call. A call that exists has no sign. If each call is new, use a `text` block with no signs.
  - The tree shows only the order of the run. It has no comments, no error types and no criteria. Name the condition of a branch.
  - The rules and their criteria are comments in the pseudocode of Implementation: a limit, a side effect, a reason for the order, or an error.
- `### Implementation` has its functions in the order of the call tree. Each one is in the tree. A function that a signature makes clear has only its signature.
- Put `file:line` only in the tables. In sentences, use the name of the function.
- Write a test case in plain words: who does what, then `→`, then the exact value or message. Put the data that the cases share at the start of Test Cases. Do not write code in a test case. Give a call or a value a name in the shared data, and use the name.
- Write a process and a calculation as code. Do not write the steps as a list.
- A route is one `####` part with its method and path. Give the pseudocode of the handler, then the table `| Status | When |`. It has one row for each status: first each success, then each error with its exact messages.
- For a flow of an app with a screen, read `user-interface.md` in the folder of this file. Then write `### User Interface`, the call tree from the screen, and `#### User Interface Tests`.
- A plain command in a terminal has no User Interface part. Its Implementation gives the command with its options, the output, each error text and each exit code.
- Put each test case in `### Test Cases` of the flow that it tests, in the `####` group that fits: Unit Tests, Integration Tests, Edge Cases, User Interface Tests or End-to-End Tests. Leave out an empty group. The IDs of the cases count through all flows.
- A case that goes through two flows is in the flow whose change can break it. A case for unchanged behavior too.
- The line above a list names the seam and its size, at its end: "through `Library` (small):". It names a fake or a server that the tests use before "through". Use the same words for the same seam in each flow, because the gate lists each seam one time.
- `### Blast Radius` is in each flow whose change can break other code. One flow at least has the safety fact with its proof. The proof is a test case of that flow.
- A test case has one behavior. If its input needs many steps, divide it.
- Each criterion has a test case at a small or medium seam. Property tests and end-to-end tests are optional, so they do not replace it.
- A test case gives the code each input that its criterion names, for example a time zone. So the interface must take that input. If it does not, the case passes with any value and proves nothing.
- If a criterion limits the number of attempts, one case proves the number. Give one failure more than the limit, and check what is left: "the mail server fails 6 times → `MailError`, and 1 failure is left" proves a limit of 5. `MailError` alone proves nothing, because code with fewer attempts also gives it.
- If a criterion says that another system gets nothing or stays unchanged, its case has that system too and checks it: "the mail server refuses 3 times → `MailError`, and the second server has 0 mails". A case with only the first server also passes when the code uses the second one.
- Do not remove an input that a criterion names. If the design is better without it, that is a decision of the user: give the criterion IDs, and recommend to keep the input or to change those criteria.
- Get each expected value from the criterion or by hand. Do not calculate it as the code does.
- Small: one process, no I/O. Medium: localhost only, for example a test database. Large: a browser or an external service.
- Use the smallest size that catches the defect. A large seam is only for a critical user flow. Its cases go in End-to-End Tests of the flow, and only its cases go there. They run in the optional e2e task, so each criterion also has a case at a small or medium seam. Leave out End-to-End Tests if the change has no user flow.
- The line of a large seam names its framework: "in the framework Playwright". If the request and the repository do not name one, it is a decision of the user. Find the options for this platform as for a library: see Approach and stack.
- For a `CHECKS_ADD` line, read the `CHECKS_GUIDE` file. Project Files then has the settings, the hook before a commit and the hook of the agent. Key Decisions names each tool with the reason of the user. Do not change a tool that a `CHECKS` line names.
- App Verification is a group of Test Cases. It is necessary if the brief has a `VERIFY` line. Else leave it out. `spec-e2e` does these cases in the running app after the full suite, as a developer who tests their own work.
  - A `VERIFY_SKILL` line says that the skill does not exist yet: a task of this plan creates it. Then write a V case for each main flow, and skip the next step.
  - Read the `SKILL.md` of each `VERIFY` skill, and the files that it names. A person can have written it in another form. Name the skill in the line above the list.
  - Each app that the change can affect gets at least one V case, with its own list and its own skill. For each other app with a skill, write one sentence in Test Cases of the first flow: the name of its skill, and why the change cannot affect the app.
  - Write one V case for each user flow that the change adds or changes. Each `Flow` of `Success Criteria` in `requirements.md` has a V case, with a `Typical input`. Give the steps that a user can do, the exact data, and the result that a user can see. Name the side effect too, such as a saved row or a sent mail.
  - If the change has no visible effect, write one V case for the flow that it can break.
  - A V case has no seam and does not replace a test case.
- At a seam, use the real implementation. Then a fake (in memory), then a stub. Use a mock only for a slow or uncontrolled boundary, such as an external API. Test a rollback on the real database.
- One test case checks one result. Two results are two cases.
- Each `Typical input` of `Success Criteria` in `requirements.md` is the input of at least one test case. Use the example file of the user, if there is one.
- Each case names its own inputs. The shared data holds only what all cases of the flow use.
- Add a property only if a universal rule exists: round trip, limit, order, total. Else write `**No property:** <reason>`.
- Optional sections: `Key Decisions` (more than one real choice that a reader can question, a selected pattern, or a practice that you left out), `Migration and Compatibility` (a public interface or stored data changes), `Glossary` (new terms).
- Do not write a task plan here.

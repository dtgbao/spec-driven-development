# How to write design.md at level high

The user wants a design of systems, not of code. `design.md` in this folder has the rules, and its headings stay. This table replaces its table of Content. Its parts Flows and Show it as code do not apply. `## Components and Interfaces` replaces `### Flows` and the part of each flow. A topic part, such as `## Mail States`, comes after it if a state changes with time. Then come Data Models, `## Error Handling` and `## Testing Strategy`, because no flow has their content.

| Part | Content |
|---|---|
| Architecture | Design Approach, as in `design.md`. Its tree is the only file tree. A diagram of all systems and the data flow between them |
| Alternatives Considered | A code block with the components and messages of each shape |
| Components and Interfaces | A component table and a message table |
| Topic parts | The states, and who moves them |
| User Interface | Only for a change that a user sees. See below |
| Data Models | The owner of each entity, a state diagram, and what deletes each stored item |
| Error Handling | Each system that fails or is slow, and what the user sees |
| Leave out | Function bodies, private names, field types |

Principles and the other rules of `design.md` name parts of a flow. At this level, their result goes here:

| Part of a flow | Goes into |
|---|---|
| Files | Nowhere. Only Design Approach has a tree |
| Call Tree, Implementation | Components and Interfaces, or a topic part |
| An error | Error Handling |
| Test Cases, Blast Radius | Testing Strategy |

Components and Interfaces has these two tables:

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

The groups of test cases, App Verification and Blast Radius are `###` parts of Testing Strategy. The line above a list names its seam by its ID:

```markdown
## Testing Strategy

<One sentence: the test files and the suite that they extend. Then the setup that all cases share.>

### Seams

- **S1** (small): `<interface>`. Catches: <defects>. Misses: <defects>.

### Integration Tests

Test the flow from the job to the mail server (S1):

- **TC-1**: <Steps in plain words, with exact input> → <exact value or message> (1.1)

### Blast Radius

**Safety fact:** <one sentence that a test can prove>

**Proof:** TC-1

| Code | What can break |
|------|----------------|
| `src/x/report.py:10` | <One sentence> |
```

For a change that a user sees, write these parts. `user-interface.md` has the forms of an error:

- `## User Interface`, before Data Models, with `### User Flow` (a Mermaid flowchart), `### Component Tree` and `### State`.
- `### User Interface Errors` in Error Handling: `| Failure | Shown as | The user sees | The user can |`.
- `### User Interface Tests` in Testing Strategy. Each quoted text of the errors has a case.

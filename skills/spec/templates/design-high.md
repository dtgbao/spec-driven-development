# How to write design.md at level high

The user wants a design of systems, not of code. `design.md` in this folder has the rules, and its headings stay. This table replaces its table of Content. Its table in Show it as code does not apply.

| Part | Content |
|---|---|
| Architecture | No file tree. A diagram of all systems and the data flow between them |
| Alternatives Considered | A code block with the components and messages of each shape |
| Components and Interfaces | A component table and a message table |
| Topic parts | The states, and who moves them |
| User Interface | User Flow, Component Tree, State, and the errors and tests |
| Data Models | The owner of each entity, a state diagram, and what deletes each stored item |
| Error Handling | Each system that fails or is slow, and what the user sees |
| Leave out | Function bodies, private names, field types |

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

# Design Document: Overdue Mail

## Introduction

Members forget the due date, so the desk calls 30 of them each week. This feature sends one mail to a member on the day after the due date. The desk must stay responsive while the mails go out.

---

## Overview

A daily job finds the overdue loans and puts one message for each loan in a queue. A worker sends the mails, so the desk never waits for the mail server.

---

## Architecture

The job and the worker are new processes. `Library` stays the only owner of the loans.

```mermaid
flowchart LR
    Job[Daily Job] -->|list overdue loans| Library
    Job -->|mail.due| Worker[Mail Worker]
    Worker -->|send| Server[Mail Server]
    Worker -->|mail.sent| Library
```

### File Changes

`!` is changed, `+` is new. A file with no mark reads the changed state.

```diff
 src/lending/
!├── loans.py     # the state of each mail
 ├── report.py    # reads `fee`
+└── mail/        # the job and the worker
```

### Alternatives Considered

#### Shape A: a queue and a worker (selected)

```text
Daily Job -> mail.due -> Mail Worker -> Mail Server
```

#### Shape B: the desk sends the mail

```text
Desk -> Library -> Mail Server
```

**Reason:** in Shape B, the desk waits when the mail server is slow.

---

## Components and Interfaces

Each component is one process, except the Mail Server, which is an outside system.

| Component | Responsibility |
|---|---|
| Library | Owns the loans and the state of each mail |
| Daily Job | Finds the overdue loans one time each day |
| Mail Worker | Sends one mail for each message |
| Mail Server | Outside system. Delivers the mail |

### Messages

Each message has one receiver.

| Message | From | To | Data | On failure |
|---|---|---|---|---|
| `list overdue loans` | Daily Job | Library | The date | The job stops, and the next run finds the same loans |
| `mail.due` | Daily Job | Mail Worker | Loan ID, due date | 3 attempts, then the mail is `failed` |
| `send` | Mail Worker | Mail Server | Address, text | The worker tries `mail.due` again |
| `mail.sent` | Mail Worker | Library | Loan ID, result | The worker sends the result again |

---

## Data Models

`Library` owns the state of the mail. It deletes the state when the member returns the loan.

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> sent
    queued --> failed: 3 attempts
```

---

## Error Handling

| Condition | Guard | Result |
|---|---|---|
| The mail server refuses 3 times | The worker counts the attempts | The mail is `failed`, and the desk sees it in the day report |

---

## Testing Strategy

The cases use one loan with the due date 2026-03-15 and a mail server in memory.

### Seams

- **S1** (small): the Daily Job and the Mail Worker with a queue in memory. Catches: lost and double mails. Misses: the real queue.

### Integration Tests

Test the flow from the job to the mail server (S1):

- **TC-1**: the job runs on 2026-03-16 → the mail server has 1 mail (pending)
- **TC-2**: the job runs two times on 2026-03-16 → the mail server has 1 mail (pending)
- **TC-3**: the mail server refuses 4 times → the mail is `failed`, and 1 refusal is left (pending)
- **TC-4**: a member returns the loan on 2026-03-18 with no mail → fee 0.75 (pending)

### Blast Radius

**Safety fact:** the state of the mail does not change the fee of a loan.

**Proof:** TC-4

| Code | What can break |
|------|----------------|
| `src/lending/loans.py:70` | It reads the loan to calculate the fee |

---

## Correctness Properties

### Property 1: One loan gets one mail or less

For any number of job runs on one day, a loan has one mail or less.

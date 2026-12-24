# Design Document: Loan Renewal

## Introduction

The desk gets 20 renewal calls each day from members who want to keep a book longer. This feature lets a member renew an active loan one time, for 14 days.

---

## Overview

`Library.renew` moves the due date of a loan and counts the renewal on the loan.

---

## Architecture

`Library` owns all loans. The change stays in `src/lending/loans.py`.

### Systems Touched

| System | File | Change |
|---|---|---|
| Loans | `src/lending/loans.py:25` | New field and method |
| Report | `src/lending/report.py:8` | None. It reads `fee` |

### Alternatives Considered

#### Shape A: method on Library (selected)

```python
def renew(self, loan_id: int, today: date) -> Loan: ...
```

#### Shape B: a Renewals module

```python
class Renewals:
    def renew(self, loan: Loan, today: date) -> Loan: ...
```

**Rejected:** Shape B.

**Reason:** two modules own the due date in Shape B.

---

## Components and Interfaces

### `Library.renew(loan_id: int, today: date) -> Loan`

```python
def renew(self, loan_id: int, today: date) -> Loan:
    loan = self.loan(loan_id)
    if loan.renewals == 1:  # 1.2, before a write, so the due date stays
        raise LoanError("renewal limit reached")
    loan.due += timedelta(days=LOAN_DAYS)  # from the due date, so no day is lost
    loan.renewals += 1
    return loan
```

---

## Data Models

`Loan.renewals: int = 0`. `Library` is the only writer.

---

## Error Handling

A second renewal raises `LoanError("renewal limit reached")`.

---

## Testing Strategy

### Seams

- **S1** (small): `Library` public methods. Catches: wrong dates, fees and errors. Misses: report totals.

### Unit Tests

Test one operation at a time through `Library` (S1):

- **TC-1**: loan due 2026-03-15, renew on 2026-03-10 → due is 2026-03-29 (1.1)
- **TC-2**: second renewal → LoanError "renewal limit reached" (1.2)
- **TC-5**: refused second renewal of a loan due 2026-03-29 → due is 2026-03-29 (1.3)

### Integration Tests

Test the late fee after a renewal through `Library` (S1):

- **TC-3**: renewed loan due 2026-03-29, return on 2026-03-31 → fee 0.50 (2.1)
- **TC-4**: loan with no renewal, return on 2026-03-18 → fee 0.75 (2.1)

### App Verification

Drive the running app with `verify-lending`:

- **V1**: renew loan 1 at the desk, then print the day report → the report shows the due date 2026-03-29 (1.1)
- **V2**: renew loan 1 a second time at the desk → the desk shows "renewal limit reached" (1.2)

### Blast Radius

**Safety fact:** the fee of a loan that has no renewal does not change.

**Proof:** TC-4

| Code | What can break |
|------|----------------|
| `src/lending/loans.py:70` | It calculates the fee from `loan.due`, so a wrong due date changes the fee |

---

## Correctness Properties

### Property 1: A renewal adds 14 days

*For any* active loan, the new due date is the old due date plus 14 days.

**Validates: Requirements 1.1**

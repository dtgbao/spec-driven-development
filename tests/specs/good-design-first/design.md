# Design Document: Loan Renewal

## Introduction

The desk gets 20 renewal calls each day from members who want to keep a book longer. This feature lets a member renew an active loan one time, for 14 days.

---

## Overview

`Library.renew` moves the due date of a loan and counts the renewal on the loan.

---

## Architecture

`Library` owns all loans. The change stays in `src/lending/loans.py`.

### Design Approach

One module with the rules: the desk calls `Library`, and `Library` keeps the loans. The change keeps it.

### Flows

| Flow | Trigger | Data in | Data out |
|------|---------|---------|----------|
| Renew a loan | The desk calls `Library.renew` | Loan ID, today | The loan with its new due date |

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

## Data Models

```python
@dataclass
class Loan:
    due: date
    renewals: int = 0  # new. Only `Library` writes it
```

---

## Renew a loan

The desk renews an active loan, and the member gets 14 more days.

### Files

```diff
 src/lending/
!└── loans.py  # Loan.renewals and Library.renew
 tests/
+└── test_renew.py
```

### Call Tree

```diff
+Library.renew(loan_id, today) -> Loan
+├── Library.loan(loan_id) -> Loan
+│     # LoanError: unknown loan
+├── refuse a second renewal
+│     # LoanError, before a write (1.2, 1.3)
+└── loan.due, loan.renewals
+      # save: the two fields change together (1.1)
```

### Implementation

#### `Library.loan(loan_id: int) -> Loan`

It raises `LoanError("unknown loan: {loan_id}")` for an unknown ID.

#### `Library.renew(loan_id: int, today: date) -> Loan`

```python
def renew(self, loan_id: int, today: date) -> Loan:
    loan = self.loan(loan_id)
    if loan.renewals == 1:
        # before a write, so the due date stays (1.2, 1.3)
        raise LoanError("renewal limit reached")
    # from the due date, so no day is lost (1.1)
    loan.due += timedelta(days=LOAN_DAYS)
    loan.renewals += 1
    return loan
```

### Test Cases

#### Unit Tests

Test one operation at a time through `Library` (small):

- **TC-1**: loan due 2026-03-15, renew on 2026-03-10 → due is 2026-03-29 (1.1)
- **TC-2**: second renewal → LoanError "renewal limit reached" (1.2)
- **TC-5**: refused second renewal of a loan due 2026-03-29 → due is 2026-03-29 (1.3)

#### Integration Tests

Test the late fee after a renewal through `Library` (small):

- **TC-3**: renewed loan due 2026-03-29, return on 2026-03-31 → fee 0.50 (2.1)
- **TC-4**: loan with no renewal, return on 2026-03-18 → fee 0.75 (2.1)

#### App Verification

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

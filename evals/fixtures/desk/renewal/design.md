# Design Document: Loan Renewal

## Overview

`Library.renew` moves the due date of a loan and counts the renewal on the loan. The new command `desk renew LOAN` calls it.

---

## Architecture

`Library` owns all loans. The command line loads the library, does one action and saves it.

### Systems Touched

| System | File | Change |
|---|---|---|
| Loans | `src/desk/loans.py:16` | New field and method |
| Data file | `src/desk/store.py:27` | New field of a loan |
| Command line | `src/desk/__main__.py:40` | New command |

### Alternatives Considered

#### Shape A: a method on Library (selected)

```python
def renew(self, loan_id: int) -> Loan: ...
```

#### Shape B: a new loan for each renewal

```python
def renew(self, loan_id: int, today: date) -> Loan: ...  # returns a loan with a new id
```

**Rejected:** Shape B.

**Reason:** the day report counts the old loan as a return.

---

## Components and Interfaces

### `Library.renew(loan_id: int) -> Loan`

```python
def renew(self, loan_id: int) -> Loan: ...
```

---

## Data Models

`Loan.renewals: int = 0`. `Library` is the only writer. The data file keeps the field.

---

## Error Handling

A second renewal raises `DeskError("renewal limit reached: 1")` for loan 1. `Library.loan` raises the present error for a returned loan.

---

## Testing Strategy

### Seams

- **S1** (small): `Library` public methods. Catches: wrong dates, fees and errors. Misses: the command line and the data file.

### Unit Tests

Test one operation at a time through `Library` (S1):

- **TC-1**: loan due 2026-03-16, renew → due is 2026-03-30 (1.1)
- **TC-2**: second renewal of loan 1 → DeskError "renewal limit reached: 1" (1.2)
- **TC-3**: refused second renewal of a loan due 2026-03-30 → due is 2026-03-30 (1.3)
- **TC-4**: renewal of loan 1 after its return → DeskError "loan already returned: 1" (2.1)
- **TC-7**: refused renewal of a returned loan due 2026-03-16 → due is 2026-03-16 (2.2)
- **TC-5**: renewed loan due 2026-03-30, return on 2026-04-01 → fee 0.50 (3.1)
- **TC-6**: loan due 2026-03-16 with no renewal, return on 2026-03-19 → fee 0.75 (3.1)

### App Verification

Drive the running app with `verify-desk`:

- **V1**: lend b-1 to m1 on 2026-03-02, renew loan 1, then list the loans → the list shows loan 1 with the due date 2026-03-30 (1.1)
- **V2**: lend b-1 to m1 on 2026-03-02, renew loan 1 two times → the second shows "renewal limit reached: 1", and the due date stays 2026-03-30 (1.2, 1.3)

### Blast Radius

**Safety fact:** the fee of a loan that has no renewal does not change.

**Proof:** TC-6

| Code | What can break |
|------|----------------|
| `src/desk/loans.py:54` | It calculates the fee from `loan.due`, so a wrong due date changes the fee |

---

## Correctness Properties

**No property:** the rule has one renewal and one date, and TC-1 to TC-3 cover both.

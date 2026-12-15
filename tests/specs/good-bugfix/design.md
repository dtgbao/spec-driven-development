# Bugfix Design: Due-date Fee

## Overview

The guard in `late_fee` excludes day 0. One comparison changes.

---

## Bug Details

`late_fee` returns 0.25 when `days_late` is 0.

---

## Root Cause

`src/lending/loans.py:32` tests `days_late < 0`. Day 0 goes to `max(days_late, 1)`.

---

## Architecture

The change stays in `late_fee`.

---

## Systems Touched

| System | File | Change |
|---|---|---|
| Fees | `src/lending/loans.py:30` | One comparison |

---

## Alternatives Considered

### Shape A: correct the guard (selected)

```python
def late_fee(due: date, returned: date) -> Decimal: ...
```

### Shape B: test the date in the caller

```python
def return_book(self, loan_id: int, today: date) -> Decimal: ...
```

**Reason:** two functions own the fee rule in Shape B.

---

## Fix Implementation

Change `days_late < 0` to `days_late <= 0`.

---

## Components and Interfaces

`late_fee(due: date, returned: date) -> Decimal`. The signature does not change.

---

## Data Models

No change. `Library` owns `Loan.fee`.

---

## Error Handling

No new error.

---

## Blast Radius

### Risks

- `src/lending/report.py:10` adds the fees of one day, so the daily total changes.

**Safety fact:** the fee for each late return does not change.

**Proof:** TC-2

---

## Testing Strategy

- **S1** (small): `Library.return_book`. Catches: a wrong fee. Misses: report totals.

### Exploration Tests

Test the fee through `Library.return_book` (S1):

- **TC-1**: Return on the due date, 2026-03-15 → fee 0.00 (1.1, 2.1)

### Preservation Tests

Test the fee through `Library.return_book` (S1):

- **TC-2**: Return 3 days late, on 2026-03-18 → fee 0.75 (3.1)

---

## Correctness Properties

**No property:** the rule has two exact cases, and the table covers each of them.

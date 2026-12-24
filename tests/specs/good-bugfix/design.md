# Bugfix Design: Due-date Fee

## Overview

The guard in `late_fee` excludes day 0. One comparison changes.

---

## Bug Details

A return on the due date passes the guard.

```python
if days_late < 0:  # 0 on the due date, so the guard is false
    return Decimal("0.00")
return DAILY_FEE * max(days_late, 1)  # 0 becomes 1, so the fee is 0.25
```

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

Day 0 gets the answer of an early return.

```diff
 def late_fee(due: date, returned: date) -> Decimal:
     days_late = (returned - due).days
-    if days_late < 0:
+    if days_late <= 0:    # 2.1, the due date is not late
         return Decimal("0.00")
```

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

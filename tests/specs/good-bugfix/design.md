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

## Fix Implementation

Day 0 gets the answer of an early return.

```diff
--- a/src/lending/loans.py
+++ b/src/lending/loans.py
 def late_fee(due: date, returned: date) -> Decimal:
     days_late = (returned - due).days
-    if days_late < 0:
+    if days_late <= 0:  # the due date is not late (2.1)
         return Decimal("0.00")
```

### Alternatives Considered

#### Shape A: correct the guard (selected)

```python
def late_fee(due: date, returned: date) -> Decimal: ...
```

#### Shape B: test the date in the caller

```python
def return_book(self, loan_id: int, today: date) -> Decimal: ...
```

**Reason:** two functions own the fee rule in Shape B.

---

## Testing Strategy

The tests extend the suite in `tests/`.

### Seams

- **S1** (small): `Library.return_book`. Catches: a wrong fee. Misses: report totals.

### Exploration Tests

Test the fee through `Library.return_book` (S1):

- **TC-1**: Return on the due date, 2026-03-15 → fee 0.00 (1.1, 2.1)

### Preservation Tests

Test the fee through `Library.return_book` (S1):

- **TC-2**: Return 3 days late, on 2026-03-18 → fee 0.75 (3.1)

### Blast Radius

**Safety fact:** the fee for each late return does not change.

**Proof:** TC-2

| Code | What can break |
|------|----------------|
| `src/lending/report.py:10` | It adds the fees of one day, so the daily total changes |

---

## Correctness Properties

**No property:** the rule has two exact cases, and the table covers each of them.

# Design Document: remove-expense

## Overview

`Report` gets the method `remove`, next to `add`. It uses the two refusals that `attach_receipt` has today.

---

## Architecture

The change is one method of `Report`, which owns the expenses.

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Reports | `src/expenses/reports.py:28` | New method |
| Total | `src/expenses/reports.py:43` | None. It adds the amounts of the expenses that are left |
| Submission | `src/expenses/reports.py:37` | None. It checks the receipts of the expenses that are left |

### Alternatives Considered

#### Shape A: take the expense out of the report (selected)

```python
def remove(self, expense_id: str) -> None: ...
```

#### Shape B: mark the expense as removed

```python
@dataclass
class Expense:
    removed: bool = False
```

**Reason:** With Shape B, `add`, `submit` and `total` must each skip a removed expense. Nobody asked for an undo.

---

## Components and Interfaces

### `Report.remove(expense_id: str) -> None`

It goes after `add`, checks the two refusals in the order of `attach_receipt`, and takes the expense out of `expenses`.

**Raises:** `ReportError`, see Error Handling.

---

## Data Models

No type changes. `Report` stays the only owner of `expenses`, and a removal deletes the entry of the id.

---

## Error Handling

| Condition | Guard | Error message |
|-----------|-------|---------------|
| The report is submitted | `self.submitted` | `"report is submitted: {self.id}"` |
| The report does not have the expense | `expense_id not in self.expenses` | `"unknown expense: {expense_id}"` |

---

## Testing Strategy

The cases go into `tests/test_remove.py`. Each case starts with the report `r1`. It has the expense `e1` of 18.50 and the expense `e2` of 11.00, both with no receipt.

### Seams

- **S1** (small): the public methods of `Report`. Catches: a wrong total, a wrong refusal, a changed report. Misses: the screen that calls the report.

### Unit Tests

Test one operation at a time through `Report` (S1):

- **TC-1**: Remove `e1` → the report has only `e2` (1.1)
- **TC-2**: Remove `e1` → the total is 11.00 (1.2)
- **TC-3**: Attach a receipt to `e1`, then remove `e1` → the report has only `e2` (1.3)
- **TC-4**: Remove `e9` → `ReportError` with `unknown expense: e9` (3.1)
- **TC-5**: Remove `e9` → the report still has `e1` and `e2` (3.2)

### Integration Tests

Test a flow of many steps through `Report` (S1):

- **TC-6**: Remove `e1`, then add a new `e1` of 20.00 → the total is 31.00 (2.1)
- **TC-7**: Attach a receipt to `e2`, remove `e1`, then submit → the report is submitted (2.2)

### Edge Cases

Test a submitted report through `Report` (S1). Both expenses have a receipt before the submission:

- **TC-8**: Submit, then remove `e1` → `ReportError` with `report is submitted: r1` (4.1)
- **TC-9**: Submit, then remove `e1` → the total is still 29.50 (4.2)
- **TC-10**: Submit, then remove `e9` → `ReportError` with `report is submitted: r1` (4.3)

### Blast Radius

**Safety fact:** a submitted report does not change.

**Proof:** TC-9

| Code | What can break |
|------|----------------|
| `src/expenses/reports.py:43` | The total of a submitted report changes if a removal passes |

---

## Correctness Properties

**No property:** the rule has a small number of exact cases, and the test cases cover each one.

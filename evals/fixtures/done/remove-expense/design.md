# Design Document: remove-expense

## Overview

Add `Report.remove` to `src/expenses/reports.py`, next to `add`. It reuses the two error messages that `add` and `attach_receipt` already give. `total()` reads `expenses` on each call, so it needs no change.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Guard order | Submitted check first, then unknown id | Criterion 3.1 asks for it. `attach_receipt` has the same order |
| Return value | `None` | Criterion 1.3 asks for it. `add` returns `None` too |
| Receipt file | `remove` does not touch files | `Report` holds only the receipt key, and finance keeps each file |

---

## Architecture

The change is one method on `Report`. No other module calls `Report` except its tests.

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Report | `src/expenses/reports.py:22` | New method `remove` |
| Report tests | `tests/test_reports.py:7` | New test cases |
| `Report.total` | `src/expenses/reports.py:43` | None. It sums `expenses.values()` on each call |
| `Report.submit` | `src/expenses/reports.py:37` | None. It reads `expenses`, so a removed expense no longer needs a receipt |
| Package exports | `src/expenses/__init__.py:2` | None. A method needs no export |

### Alternatives Considered

#### Shape A: Method on Report (selected)

```python
class Report:
    def remove(self, expense_id: str) -> None: ...
```

#### Shape B: Function outside Report

```python
def remove_expense(report: Report, expense_id: str) -> None: ...
```

**Reason:** `Report` owns `expenses` and the submitted guard. `add` and `attach_receipt` are methods, so a function gives callers two ways to change a report.

---

## Components and Interfaces

### `Report.remove(expense_id: str) -> None`

Goes after `add`. It refuses a submitted report, then an unknown id, then deletes the expense.

```python
def remove(self, expense_id: str) -> None:
    if self.submitted:
        raise ReportError(f"report is submitted: {self.id}")
    if expense_id not in self.expenses:
        raise ReportError(f"unknown expense: {expense_id}")
    del self.expenses[expense_id]
```

**Raises:** `ReportError` (code `report`, not retryable).

---

## Data Models

`Report` owns `expenses`, a dict keyed by expense id. No field changes.

```python
@dataclass
class Report:
    expenses: dict[str, Expense]  # remove deletes one key
    submitted: bool  # remove only reads it
```

---

## Error Handling

| Condition | Guard | Error message |
|-----------|-------|---------------|
| Report is submitted | `self.submitted` | `"report is submitted: {self.id}"` |
| Report has no such expense | `expense_id not in self.expenses` | `"unknown expense: {expense_id}"` |

---

## Testing Strategy

The cases go in `tests/test_reports.py` and extend its `ReportTests` suite. They use these names:

- **Open report:** `setUp` builds report r1 with expense e1 (Taxi, 18.50).
- **Second expense:** e2 (Lunch, 11.00), added to r1 when a case says so.
- **Submitted report:** r1 after a receipt is attached to e1 and the report is submitted.

### Seams

- **S1** (small): `Report.remove` on a real `Report`. Catches: a wrong guard, a wrong guard order, a wrong total, a change after a refusal. Misses: how a caller shows errors.

### Unit Tests

Test one operation at a time through `Report` (S1):

- **TC-1**: Remove e1 from the open report with e1 and e2 → `expenses` holds only e2 (1.1)
- **TC-2**: Remove e1 from the open report with e1 and e2 → the total is 11.00 (1.2)
- **TC-3**: Remove e1 from the open report → the call gives `None` (1.3)
- **TC-4**: Remove e1, the only expense → `expenses` is empty and the total is 0.00 (1.4)
- **TC-8**: Remove e9 from the open report → `ReportError` with `unknown expense: e9` (4.1)

### Integration Tests

Test a flow of many steps through `Report` (S1):

- **TC-10**: Remove e1 two times from the open report → the second call gives `ReportError` with `unknown expense: e1` (4.3)

### Edge Cases

Test the refusals through `Report` (S1):

- **TC-5**: Remove e1 from the submitted report → `ReportError` with `report is submitted: r1` (2.1)
- **TC-6**: Remove e1 from the submitted report → `expenses` still holds e1 and the total is 18.50 (2.2)
- **TC-7**: Remove e9 from the submitted report → `ReportError` with `report is submitted: r1` (3.1)
- **TC-9**: Remove e9 from the open report → `expenses` still holds e1 only (4.2)

### Blast Radius

**Safety fact:** A refused `remove` leaves `expenses` and `total()` as they were.

**Proof:** TC-6

| Code | What can break |
|------|----------------|
| `src/expenses/reports.py:37` | `submit` checks the receipts of the expenses that remain, so a removed expense no longer blocks it |
| `src/expenses/reports.py:43` | `total` sums the expenses that remain |

---

## Correctness Properties

**No property:** the standard library has no property-test tool, and TC-1 to TC-4 give the exact totals by hand.

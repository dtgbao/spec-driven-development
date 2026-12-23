# Implementation Plan: remove-expense

## Overview

The first slice removes an expense. The second slice refuses a removal that is not permitted.

## Tasks

### 1. Remove an expense

_Requirements: 1.1, 1.2, 1.3, 2.1, 2.2_

- [ ] 1.1 Write failing tests (TC-1, TC-2, TC-3, TC-6, TC-7)
- [ ] 1.2 Add `remove(expense_id)` to `Report`

**Acceptance:** the report and its total do not have the removed expense.

### 2. Refuse a removal that is not permitted

_Requirements: 3.1, 3.2, 4.1, 4.2, 4.3_

- [ ] 2.1 Write failing tests (TC-4, TC-5, TC-8, TC-9, TC-10)
- [ ] 2.2 Refuse a submitted report, then an unknown expense

**Acceptance:** each refusal has its message, and the report does not change.

### 3. Verify the full suite

- [ ] 3.1 Run all tests
- [ ] 3.2 Check that a submitted report does not change (TC-9)

**Acceptance:** all tests pass.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2"] },
    { "id": 2, "tasks": ["3"] }
  ],
  "details": {
    "1": {
      "design": ["Report.remove"],
      "files": ["src/expenses/reports.py", "tests/test_remove.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_remove"
    },
    "2": {
      "design": ["Report.remove", "Error Handling"],
      "files": ["src/expenses/reports.py", "tests/test_remove.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_remove"
    },
    "3": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

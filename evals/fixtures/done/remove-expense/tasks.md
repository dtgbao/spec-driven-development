# Implementation Plan: remove-expense

## Overview

Task 1 gives the thinnest result: remove an expense from an open report. Tasks 2 and 3 add the two refusals in the order that the criteria ask for: submitted first, unknown id second.

## Tasks

### 1. Remove an expense from an open report

_Requirements: 1.1, 1.2, 1.3, 1.4_

- [x] 1.1 Write failing tests for removal (TC-1, TC-2, TC-3, TC-4)
- [x] 1.2 Add `remove(expense_id)` to `Report`: delete the expense

**Acceptance:** after `remove("e1")` on an open report, `expenses` and `total()` leave out e1.

### 2. Refuse removal from a submitted report

_Requirements: 2.1, 2.2, 3.1_

- [x] 2.1 Write failing tests for the submitted refusal (TC-5, TC-6, TC-7)
- [x] 2.2 Add the guard: the report must not be submitted, checked first

**Acceptance:** `remove` on a submitted report raises `report is submitted: r1` and changes nothing.

### 3. Refuse removal of an unknown expense

_Requirements: 4.1, 4.2, 4.3_

- [x] 3.1 Write failing tests for the unknown id (TC-8, TC-9, TC-10)
- [x] 3.2 Add the guard: the expense id must be in `expenses`

**Acceptance:** `remove` of an unknown id raises `unknown expense: e9` and changes nothing.

### 4. Verify the full suite

- [x] 4.1 Run all tests
- [x] 4.2 Check that a refused remove changes nothing (TC-6)

**Acceptance:** all tests pass.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2"] },
    { "id": 2, "tasks": ["3"] },
    { "id": 3, "tasks": ["4"] }
  ],
  "details": {
    "1": {
      "design": ["Report.remove"],
      "files": ["src/expenses/reports.py", "tests/test_reports.py"],
      "tests": ["tests/test_reports.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_reports -k test_remove_open"
    },
    "2": {
      "design": ["Report.remove", "Error Handling"],
      "files": ["src/expenses/reports.py", "tests/test_reports.py"],
      "tests": ["tests/test_reports.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_reports -k test_remove_submitted"
    },
    "3": {
      "design": ["Report.remove", "Error Handling"],
      "files": ["src/expenses/reports.py", "tests/test_reports.py"],
      "tests": ["tests/test_reports.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_reports -k test_remove_unknown"
    },
    "4": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

## Notes

- Name the tests `test_remove_open_*`, `test_remove_submitted_*` and `test_remove_unknown_*`, so each `verify` command finds the tests of its task.
- `Report` does not touch receipt files. Do not add file code.

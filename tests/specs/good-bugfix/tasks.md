# Implementation Plan: Due-date Fee

## Overview

The guard runs first. The fix follows.

## Tasks

### 1. Keep the fee of a late return

_Bugfix: 3.1_

- [ ] 1.1 Write a test that passes before the change (TC-2)

**Acceptance:** the fee is 0.75 for 3 days.

### 2. Charge nothing on the due date

_Bugfix: 1.1, 2.1_

- [ ] 2.1 Write failing tests (TC-1)
- [ ] 2.2 Add the smallest code that passes

**Acceptance:** the fee is 0.00.

### 3. Verify the full suite

- [ ] 3.1 Run all tests
- [ ] 3.2 Check the blast radius (TC-2)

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
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_late.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_late"
    },
    "2": {
      "design": ["Fix Implementation"],
      "files": ["src/lending/loans.py", "tests/test_due_date.py"],
      "depends_on": ["1"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_due_date"
    },
    "3": {
      "kind": "final",
      "depends_on": ["2"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

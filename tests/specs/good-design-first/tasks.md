# Implementation Plan: Loan Renewal

## Overview

The first slice is the thinnest path. The next slices add the limit and the proof.

## Tasks

### 1. Renew an active loan

_Requirements: 1.1_

- [ ] 1.1 Write failing tests (TC-1)
- [ ] 1.2 Add the smallest code that passes
- [ ] 1.3* Write property tests (P1)

**Acceptance:** the due date is 14 days later.

### 2. Keep the fee without a renewal

_Requirements: 2.1_

- [ ] 2.1 Write a test that passes before the change (TC-4)

**Acceptance:** the fee is 0.75 for a return 3 days late.

### 3. Reject a second renewal

_Requirements: 1.2, 1.3, 2.1_

- [ ] 3.1 Write failing tests (TC-2, TC-3, TC-5)
- [ ] 3.2 Add the smallest code that passes

**Acceptance:** the error is "renewal limit reached" and the fee uses the new due date.

### 4. Verify the full suite

- [ ] 4.1 Run all tests
- [ ] 4.2 Check the blast radius (TC-4)

**Acceptance:** all tests pass.

### 5. Verify the renewal in the running app

_Requirements: 1.1, 1.2_

- [ ] 5.1 Drive the app with `verify-lending` (V1, V2)

**Acceptance:** each flow shows its result in the running app.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "2"] },
    { "id": 1, "tasks": ["3"] },
    { "id": 2, "tasks": ["4"] },
    { "id": 3, "tasks": ["5"] }
  ],
  "details": {
    "1": {
      "design": ["Renew a loan"],
      "files": ["src/lending/loans.py", "tests/test_renew.py"],
      "tests": ["tests/test_renew.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_renew"
    },
    "2": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_fee_guard.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_fee_guard"
    },
    "3": {
      "design": ["Library.renew"],
      "files": ["src/lending/loans.py", "tests/test_renew.py"],
      "tests": ["tests/test_renew.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_renew"
    },
    "4": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    },
    "5": {
      "kind": "verify-app"
    }
  }
}
```

## Notes

- Each test passes its own date.

# Implementation Plan: Loan Renewal

## Overview

The first slice renews a loan from the command line. The second slice adds the limit.

## Tasks

### 1. Renew an active loan

_Requirements: 1.1, 2.1, 2.2, 3.1_

- [ ] 1.1 Write failing tests (TC-1, TC-4, TC-5, TC-6, TC-7)
- [ ] 1.2 Add `Library.renew`
- [ ] 1.3 Add the command `renew LOAN`

**Acceptance:** the due date is 14 days later.

### 2. Refuse a second renewal

_Requirements: 1.2, 1.3_

- [ ] 2.1 Write failing tests (TC-2, TC-3)
- [ ] 2.2 Count the renewal in `Loan.renewals`, and keep the field in the data file
- [ ] 2.3 Refuse a renewal of a loan that has one

**Acceptance:** the error is "renewal limit reached: 1" and the due date does not change.

### 3. Verify the full suite

- [ ] 3.1 Run all tests
- [ ] 3.2 Check the blast radius (TC-6)

**Acceptance:** all tests pass.

### 4. Verify the renewal in the running app

_Requirements: 1.1, 1.2, 1.3_

- [ ] 4.1 Drive the app with `verify-desk` (V1, V2)

**Acceptance:** each flow shows its result in the running app.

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
      "design": ["Library.renew"],
      "files": ["src/desk/loans.py", "src/desk/__main__.py", "tests/test_renew.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_renew"
    },
    "2": {
      "design": ["Data Models", "Error Handling"],
      "files": ["src/desk/loans.py", "src/desk/store.py", "tests/test_renew.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_renew"
    },
    "3": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    },
    "4": {
      "kind": "verify-app",
      "files": [".agents/skills/verify-desk/features/README.md", ".agents/skills/verify-desk/features/renew-loan.md"]
    }
  }
}
```

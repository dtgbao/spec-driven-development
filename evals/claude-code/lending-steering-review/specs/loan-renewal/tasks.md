# Implementation Plan: loan-renewal

## Overview

Task 1 locks the fee of an unrenewed loan, so that the later tasks cannot change it. Tasks 2 to 4 add the renewal, then each refusal, and task 5 checks the full suite.

## Tasks

### 1. Keep the fee of an unrenewed loan

_Requirements: 5.2_

- [x] 1.1 Write the guard test for the fee with no renewal (TC-7)

**Acceptance:** a loan that is never renewed is charged 0.75 when returned on 2026-03-18.

### 2. Renew an active loan

_Requirements: 1.1, 1.2, 5.1_

- [x] 2.1 Write failing tests for the due date, the returned loan and the fee (TC-1, TC-2, TC-6)
- [x] 2.2 Add `RENEWAL_DAYS`, `MAX_RENEWALS` and `Loan.renewals`
- [x] 2.3 Add `renew(loan_id)` to `Library`: move `due` by 14 days and return the loan

**Acceptance:** a renewed loan is due 14 days after its old due date, and its fee follows the new date.

### 3. Refuse a second renewal

_Requirements: 2.1_

- [x] 3.1 Write a failing test for the second renewal (TC-3)
- [x] 3.2 Add the guard: `renewals` must be below `MAX_RENEWALS`
- [ ] 3.3* Write property tests (P1)

**Acceptance:** a second renewal raises `LoanError` and the due date does not move.

### 4. Refuse a returned or unknown loan

_Requirements: 3.1, 4.1_

- [x] 4.1 Write failing tests for a returned loan and an unknown loan (TC-4, TC-5)
- [x] 4.2 Add the guards: the loan must exist and must not be returned
- [x] 4.3 Fix [R1 P4-2] renew copies the lookup guards of return_book

**Acceptance:** a returned loan and an unknown loan raise `LoanError`.

### 5. Verify the full suite

- [x] 5.1 Run all tests
- [x] 5.2 Check that the fee of an unrenewed loan is the same (TC-7)

**Acceptance:** all tests pass.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2"] },
    { "id": 2, "tasks": ["3"] },
    { "id": 3, "tasks": ["4"] },
    { "id": 4, "tasks": ["5"] }
  ],
  "details": {
    "1": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_loans.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans"
    },
    "2": {
      "design": ["Library.renew", "Data Models"],
      "files": ["src/lending/loans.py", "tests/test_loans.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans"
    },
    "3": {
      "design": ["Error Handling"],
      "files": ["src/lending/loans.py", "tests/test_loans.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans"
    },
    "4": {
      "design": ["Error Handling"],
      "files": ["src/lending/loans.py", "tests/test_loans.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans"
    },
    "5": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

## Notes

- Put each test in `tests/test_loans.py`, as a `LoanTests` method with a name `test_<behavior>`.
- Each change of behavior and its test go in the same commit.

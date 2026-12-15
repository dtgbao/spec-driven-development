# Implementation Plan: member-active-loans

## Overview

Task 1 gives the clerk the list of one member's active loans, and the empty list. Task 2 then adds the order by due date, then by loan id from highest to lowest, and proves that the call does not change `loans()`, because the sort is where that risk is.

## Tasks

- [x] 1. The clerk sees only the active loans of one member
  - Acceptance: `active_loans("m1")` holds each active loan of `m1` and no loan of `m2`
  - Acceptance: a returned loan is not in the list, and a member with each loan returned gets `[]`
  - Acceptance: an unknown member id gets `[]` and no `LoanError`
  - _Kind: behavior_
  - _Requirements: 1.1, 1.2, 1.3, 3.1, 3.2_
  - _Design: Library.active_loans; Error Handling; S1; TC-1, TC-2, TC-3, TC-6, TC-7_
  - _Files: src/lending/loans.py, tests/test_active_loans.py_
  - _Depends on: none_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_active_loans.ActiveLoansFilterTests`_
  - [x] 1.1 Write the failing tests TC-1, TC-2, TC-3, TC-6 and TC-7 in class `ActiveLoansFilterTests`
  - [x] 1.2 Add `Library.active_loans` after `Library.loans()`, with the member filter and the `returned is None` filter

- [x] 2. The clerk sees the loans in due date order, then highest loan id first
  - Acceptance: loans with different due dates come earliest due date first
  - Acceptance: loans with the same due date come highest loan id first
  - Acceptance: after the call, `loans()` returns the loans in loan id order, with `returned` unchanged
  - _Kind: behavior_
  - _Requirements: 2.1, 2.2_
  - _Design: Library.active_loans; Blast Radius; S1, S2; TC-4, TC-5, TC-8, P1_
  - _Files: src/lending/loans.py, tests/test_active_loans.py_
  - _Depends on: 1_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_active_loans.ActiveLoansOrderTests`_
  - [x] 2.1 Write the failing tests TC-4, TC-5, TC-8 and Property 1 in class `ActiveLoansOrderTests`
  - [x] 2.2 Return `sorted(active, key=lambda l: (l.due, -l.id))`, a new list

- [x] 3. The full suite and the blast-radius checks pass
  - Acceptance: all tests pass, with the 7 tests of the baseline unchanged
  - _Kind: final_
  - _Design: Blast Radius; TC-8_
  - _Depends on: 1, 2_
  - _Verify: `PYTHONPATH=src python3 -m unittest discover -s tests`_

## Task Dependency Graph

```json
{"waves": [{"id": 0, "tasks": ["1"]}, {"id": 1, "tasks": ["2"]}, {"id": 2, "tasks": ["3"]}]}
```

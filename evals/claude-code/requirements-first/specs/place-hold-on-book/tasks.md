# Implementation Plan: place-hold-on-book

## Overview
A guard first locks the old behavior of a book with no hold, then each task adds one hold behavior to `Library` in the order of the life of a hold: kept, not before the return day, passed on, removed on collection, and the refusals of `place_hold`. All tasks change `src/lending/loans.py` and `tests/test_holds.py`, so each wave has one task.

## Notes
- All new tests are in `tests/test_holds.py`. Task 1 makes the base class `HoldTestCase`. Its `setUp` is the `setUp` of `tests/test_loans.py:11-15` (books `isbn-1` to `isbn-5`), and then `m0` checks out `isbn-1` on 2026-03-01. Each task adds one `HoldTestCase` subclass with the name in its `_Verify_`.
- All dates in the test cases are in 2026.
- The code uses the standard library only (`README.md:3`). A property test uses `random.Random` with a fixed seed.
- `place_hold` keeps the check order of the design: 1 unknown ISBN, 2 member has the book on loan, 3 member already holds the book, 4 book is on the shelf. Task 6 adds checks 1 and 4. Task 7 adds checks 2 and 3 between them.

## Tasks

- [x] 1. A returned book with no hold is free for any member
  - Acceptance: after the return of a book that has no hold, a checkout by any member with any `today` creates a loan, also a `today` before the return day
  - _Kind: guard_
  - _Requirements: 2.2_
  - _Design: Blast Radius; TC-8_
  - _Files: tests/test_holds.py_
  - _Depends on: none_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.NoHoldTests`_
  - [x] 1.1 Write the test file `tests/test_holds.py` with the base class `HoldTestCase` and the test TC-8 in the class `NoHoldTests`
  - [x] 1.2 Run the verify command. The test passes before the change. Change no code

- [x] 2. The returned book is kept for the first member in the hold queue
  - Acceptance: the member of the first `place_hold` call gets a loan on each day from the return day through the second day after it
  - Acceptance: a checkout by another member in that window raises `LoanError("book is kept for another member: <isbn>")`
  - Acceptance: a hold does not count toward the 3-loan limit
  - _Kind: behavior_
  - _Requirements: 1.1, 2.1, 2.3, 2.4, 3.1, 4.1_
  - _Design: Library._hold_state; Library.place_hold; Library.checkout; Data Models; TC-1; TC-9; TC-12; TC-16_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Depends on: 1_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.KeptForFirstTests`_
  - [x] 2.1 Write the failing tests TC-1, TC-9, TC-12 and TC-16 in the class `KeptForFirstTests`
  - [x] 2.2 Add `PICKUP_DAYS = 3` and the field `_holds`
  - [x] 2.3 Add `place_hold`. It only appends `member_id` to `_holds[isbn]` and returns `None`. It has no check yet
  - [x] 2.4 Add `_hold_state` with steps 1, 2, 3, 4 and 7. Use step 6 only for `k == 0`. Do not add step 5. Task 3 adds it
  - [x] 2.5 In `checkout`, replace the on-loan check at `loans.py:47-48` with checks 2 and 3 of `Library.checkout`. Do not remove holds after the loan. Task 5 adds this

- [x] 3. A held book cannot be collected before its return day
  - Acceptance: a checkout of a book that has holds, with a `today` before the return day, raises `LoanError("book is on loan: <isbn>")`
  - _Kind: behavior_
  - _Requirements: 2.6_
  - _Design: Library._hold_state; Key Decisions; TC-11_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Depends on: 2_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.BeforeReturnTests`_
  - [x] 3.1 Write the failing test TC-11 in the class `BeforeReturnTests`
  - [x] 3.2 Add step 5 to `_hold_state`

- [x] 4. An uncollected book passes to the next member after 3 days
  - Acceptance: on the day after the end of a pickup window, the book is kept for the next member in the hold queue for 3 days
  - Acceptance: a checkout by the member whose window ended raises `LoanError("book is kept for another member: <isbn>")`
  - _Kind: behavior_
  - _Requirements: 3.3, 3.4_
  - _Design: Library._hold_state; TC-14; TC-15; P1_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Depends on: 3_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.PassOnTests`_
  - [x] 4.1 Write the failing tests TC-14, TC-15 and Property 1 in the class `PassOnTests`
  - [x] 4.2 Use step 6 of `_hold_state` for each `k` that is less than `len(queue)`

- [x] 5. A member who collects a held book leaves the hold queue
  - Acceptance: after the checkout, the next return keeps the book for the next member in the hold queue
  - Acceptance: after the checkout, the holds that passed on are not in the hold queue
  - Acceptance: a refused checkout by the kept member at the 3-loan limit keeps the hold until the end of the pickup window
  - _Kind: behavior_
  - _Requirements: 1.2, 2.5, 3.2, 3.5, 4.2, 4.3_
  - _Design: Library.checkout; Blast Radius; TC-10; TC-13; TC-17_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Depends on: 4_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.CollectTests`_
  - [x] 5.1 Write the failing tests TC-10, TC-13 and TC-17 in the class `CollectTests`
  - [x] 5.2 In `checkout`, after the loan is stored, set `self._holds[isbn] = queue[index + 1:]` when the queue is not empty. Run this only after all checks pass

- [x] 6. Only a book that is on loan or kept can get a hold
  - Acceptance: a hold on an ISBN that is not in the catalog raises `LoanError("unknown isbn: <isbn>")`
  - Acceptance: a hold on a book that is on the shelf raises `LoanError("book is on the shelf: <isbn>")` and does not change the hold queue
  - Acceptance: a hold on a book that is kept for another member goes to the end of the hold queue
  - _Kind: behavior_
  - _Requirements: 1.3, 1.4, 1.5, 1.8_
  - _Design: Library.place_hold; Error Handling; TC-2; TC-3; TC-4_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Depends on: 5_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.NotOutTests`_
  - [x] 6.1 Write the failing tests TC-2, TC-3 and TC-4 in the class `NotOutTests`
  - [x] 6.2 Add checks 1 and 4 of `Library.place_hold`, before the append

- [x] 7. A member cannot hold a book that the member has or holds
  - Acceptance: a hold by the member who has the book on loan raises `LoanError("member has this book on loan: <member_id>")`
  - Acceptance: a hold by a member who is in the hold queue on `today` raises `LoanError("member already holds this book: <member_id>")`
  - Acceptance: a refused call does not change the result of a later call
  - _Kind: behavior_
  - _Requirements: 1.6, 1.7, 1.8_
  - _Design: Library.place_hold; Error Handling; TC-5; TC-6; TC-7; P2_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Depends on: 6_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.RepeatHoldTests`_
  - [x] 7.1 Write the failing tests TC-5, TC-6, TC-7 and Property 2 in the class `RepeatHoldTests`
  - [x] 7.2 Add checks 2 and 3 of `Library.place_hold`, between check 1 and check 4

- [x] 8. The full suite and the blast-radius checks pass
  - Acceptance: the full suite exits 0, and the 7 old tests pass
  - Acceptance: outside `.specs/`, `git status --short` lists only `src/lending/loans.py` and `tests/test_holds.py`
  - _Kind: final_
  - _Design: Blast Radius; TC-8; TC-18_
  - _Depends on: 1, 2, 3, 4, 5, 6, 7_
  - _Verify: `PYTHONPATH=src python3 -m unittest discover -s tests`_

## Task Dependency Graph

```json
{"waves": [{"id": 0, "tasks": ["1"]}, {"id": 1, "tasks": ["2"]}, {"id": 2, "tasks": ["3"]}, {"id": 3, "tasks": ["4"]}, {"id": 4, "tasks": ["5"]}, {"id": 5, "tasks": ["6"]}, {"id": 6, "tasks": ["7"]}, {"id": 7, "tasks": ["8"]}]}
```

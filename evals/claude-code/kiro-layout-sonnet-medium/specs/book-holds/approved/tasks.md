# Implementation Plan: book-holds

## Overview

A guard first fixes the safety fact: a book with no holds lends as before. Then the slices follow the life of a hold: join the queue, refusals, the reservation, the collection, the pass to the next member.

## Tasks

- [ ] 1. A book with no holds checks out as before
  - Acceptance: after a return, any member can check out the book on the return day
  - `HoldsTestCase.setUp` adds isbn-1 to isbn-5. Then `m1` checks out isbn-1 on 2026-03-01.
  - The helper `returned()` returns that loan on 2026-03-10. "Returned" in the cases means this helper.
  - [ ] 1.1 Write TC-13 in `NoHoldTests`, a subclass of `HoldsTestCase`. It passes before the change.
  - _Kind: guard_
  - _Requirements: 6.2_
  - _Design: Blast Radius; TC-13_
  - _Files: tests/test_holds.py_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.NoHoldTests`_

- [ ] 2. A member joins the hold queue of a book on loan
  - Acceptance: the queue lists the holds front first, in placement order
  - Acceptance: holds ignore the loan limit, and a member can hold a book on loan to that member
  - Acceptance: a book with no holds gives an empty queue and no last day
  - Test P1 with a loop over lists of 1 to 4 members.
  - [ ] 2.1 Write the failing tests TC-1, TC-2, TC-4, TC-9, TC-10, TC-22, P1 in `PlaceHoldTests`.
  - [ ] 2.2 Add `HOLD_DAYS`, `HoldQueue`, `_holds`, `_ready` and `_on_loan`. Use `_on_loan` in `checkout`.
  - [ ] 2.3 Add `place_hold` and `hold_queue` with the smallest body that passes. Export `HoldQueue`.
  - _Requirements: 1.1, 1.3, 1.4, 5.1, 5.2, 10.1, 10.3_
  - _Design: Data Models; Library._on_loan; Library.place_hold; Library.hold_queue; TC-1, TC-2, TC-4, TC-9, TC-10, TC-22, P1_
  - _Files: src/lending/loans.py, src/lending/__init__.py, tests/test_holds.py_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.PlaceHoldTests`_
  - _Depends on: 1_

- [ ] 3. A wrong hold or lookup is refused
  - Acceptance: a hold on an available book or an unknown ISBN is refused
  - Acceptance: a second hold by one member on one book is refused, and the queue does not change
  - Acceptance: a lookup of an unknown ISBN is refused
  - [ ] 3.1 Write the failing tests TC-5, TC-6, TC-7, TC-23 in `HoldRefusalTests`.
  - [ ] 3.2 Add the guards of `place_hold` and `hold_queue`.
  - _Requirements: 2.1, 3.1, 4.1, 10.4_
  - _Design: Library.place_hold; Library.hold_queue; Error Handling; TC-5, TC-6, TC-7, TC-23_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.HoldRefusalTests`_
  - _Depends on: 2_

- [ ] 4. A returned book waits 3 days for the front member
  - Acceptance: the lookup gives the return day plus 2 days as the last day
  - Acceptance: only the front member can check out the book, and other members can still place holds
  - [ ] 4.1 Write the failing tests TC-3, TC-11, TC-12, TC-14 in `ReservationTests`.
  - [ ] 4.2 Start the reservation in `return_book`. Add `ready_until` to `hold_queue` and the "held for another member" guard to `checkout`.
  - _Requirements: 1.2, 6.1, 7.1, 8.1, 10.2_
  - _Design: Library.return_book; Library.checkout; Library.hold_queue; TC-3, TC-11, TC-12, TC-14_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.ReservationTests`_
  - _Depends on: 3_

- [ ] 5. The front member collects the reserved book
  - Acceptance: the checkout removes the hold of that member and ends the reservation
  - Acceptance: the member can place a new hold on that book
  - Acceptance: a front member at the loan limit gets the limit message, and the reservation stays to its last day
  - [ ] 5.1 Write the failing tests TC-8, TC-15, TC-16, TC-17 in `CollectTests`.
  - [ ] 5.2 Remove the collected hold and the reservation in `checkout`.
  - _Requirements: 4.2, 8.2, 8.3, 8.4_
  - _Design: Library.checkout; TC-8, TC-15, TC-16, TC-17_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.CollectTests`_
  - _Depends on: 4_

- [ ] 6. An uncollected book passes to the next member
  - Acceptance: on day 3 after the return, the next member is at the front with a new 3-day reservation
  - Acceptance: with no next hold, the book is available on day 3
  - Test P2 with a loop over n from 1 to 3 and k from 0 to 3n - 1. Use a new `Library` for each pair.
  - [ ] 6.1 Write the failing tests TC-18, TC-19, TC-20, TC-21, P2 in `PassOnTests`.
  - [ ] 6.2 Add `_settle`. Call it after the unknown ISBN guard in `place_hold`, `checkout` and `hold_queue`.
  - _Requirements: 9.1, 9.2, 9.3_
  - _Design: Library._settle; Library.place_hold; Library.checkout; Library.hold_queue; TC-18, TC-19, TC-20, TC-21, P2_
  - _Files: src/lending/loans.py, tests/test_holds.py_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_holds.PassOnTests`_
  - _Depends on: 5_

- [ ] 7. The full suite and the blast-radius checks pass
  - Acceptance: all tests pass, and `tests/test_loans.py` and `tests/test_report.py` pass with no change
  - _Kind: final_
  - _Design: Blast Radius; TC-13_
  - _Depends on: 1, 2, 3, 4, 5, 6_
  - _Verify: `PYTHONPATH=src python3 -m unittest discover -s tests`_

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2"] },
    { "id": 2, "tasks": ["3"] },
    { "id": 3, "tasks": ["4"] },
    { "id": 4, "tasks": ["5"] },
    { "id": 5, "tasks": ["6"] },
    { "id": 6, "tasks": ["7"] }
  ]
}
```

## Notes

- Each test class in `tests/test_holds.py` is a subclass of `HoldsTestCase` from task 1.
- Each refusal raises `LoanError` before it changes a loan or a hold.

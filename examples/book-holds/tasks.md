# Implementation Plan: book-holds

## Overview

The first task protects the checkout of a book with no holds. The next tasks follow the life of a hold: place, refuse, reserve, collect, pass on.

## Tasks

### 1. Keep checkout for a book with no holds

_Requirements: 6.2_

- [ ] 1.1 Write the test setup with five books and one loan
- [ ] 1.2 Write a test that passes before the change (TC-13)

**Acceptance:** any member can check out a returned book with no holds.

### 2. Place a hold on a loaned book

_Requirements: 1.1, 1.3, 1.4, 5.1, 5.2, 10.1, 10.3_

- [ ] 2.1 Write failing tests for the queue order (TC-1, TC-2, TC-4)
- [ ] 2.2 Write failing tests for the loan limit and the empty queue (TC-9, TC-10, TC-22)
- [ ] 2.3 Define the `HoldQueue` result with `members` and `ready_until`
- [ ] 2.4 Add the hold storage to `Library`
- [ ] 2.5 Add `place_hold(member_id, isbn, today)`
- [ ] 2.6 Add `hold_queue(isbn, today)`
- [ ] 2.7* Write property tests (P1)

**Acceptance:** the queue lists the holds in placement order.

### 3. Refuse a wrong hold or lookup

_Requirements: 2.1, 3.1, 4.1, 10.4_

- [ ] 3.1 Write a failing test for each refusal (TC-5, TC-6, TC-7, TC-23)
- [ ] 3.2 Add validation: the book must be in the catalog
- [ ] 3.3 Add validation: the book must be on loan or reserved
- [ ] 3.4 Add validation: one hold for each member and book

**Acceptance:** each refusal gives its message and changes no hold.

### 4. Reserve a returned book for 3 days

_Requirements: 1.2, 6.1, 7.1, 8.1, 10.2_

- [ ] 4.1 Write failing tests for the reservation (TC-3, TC-11, TC-12, TC-14)
- [ ] 4.2 Start the reservation in `return_book`
- [ ] 4.3 Show the last collection day in `hold_queue`
- [ ] 4.4 Refuse checkout by other members

**Acceptance:** only the front member can check out the book for 3 days.

### 5. Collect a reserved book

_Requirements: 4.2, 8.2, 8.3, 8.4_

- [ ] 5.1 Write failing tests for the collection (TC-8, TC-15, TC-16, TC-17)
- [ ] 5.2 Remove the collected hold
- [ ] 5.3 Remove the reservation

**Acceptance:** the next member is at the front after the collection.

### 6. Pass an uncollected book on

_Requirements: 9.1, 9.2, 9.3_

- [ ] 6.1 Write failing tests for the expiry (TC-18, TC-19, TC-20, TC-21)
- [ ] 6.2 Remove the expired hold
- [ ] 6.3 Start 3 days for the next member
- [ ] 6.4 Make the book available when the queue is empty
- [ ] 6.5* Write property tests (P2)

**Acceptance:** on day 3 after the return, the next member can collect the book.

### 7. Verify the full suite

- [ ] 7.1 Run all tests
- [ ] 7.2 Check that lending with no holds is the same (TC-13)

**Acceptance:** all tests pass, and the old tests have no change.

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
  ],
  "details": {
    "1": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_holds.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_holds.NoHoldTests"
    },
    "2": {
      "design": ["Data Models", "Library.place_hold", "Library.hold_queue", "Queue Order"],
      "files": ["src/lending/loans.py", "src/lending/__init__.py", "tests/test_holds.py"],
      "depends_on": ["1"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_holds.PlaceHoldTests"
    },
    "3": {
      "design": ["Placing a Hold", "Error Handling"],
      "files": ["src/lending/loans.py", "tests/test_holds.py"],
      "depends_on": ["2"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_holds.HoldRefusalTests"
    },
    "4": {
      "design": ["Creating Reservations", "Last Collection Day", "Library.checkout", "Error Handling"],
      "files": ["src/lending/loans.py", "tests/test_holds.py"],
      "depends_on": ["3"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_holds.ReservationTests"
    },
    "5": {
      "design": ["Collecting a Reserved Book"],
      "files": ["src/lending/loans.py", "tests/test_holds.py"],
      "depends_on": ["4"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_holds.CollectTests"
    },
    "6": {
      "design": ["Processing Expired Reservations"],
      "files": ["src/lending/loans.py", "tests/test_holds.py"],
      "depends_on": ["5"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_holds.PassOnTests"
    },
    "7": {
      "kind": "final",
      "design": ["Blast Radius"],
      "depends_on": ["1", "2", "3", "4", "5", "6"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

## Notes

- Each refusal raises `LoanError` before it changes a loan or a hold.
- Each test class uses the setup from task 1.

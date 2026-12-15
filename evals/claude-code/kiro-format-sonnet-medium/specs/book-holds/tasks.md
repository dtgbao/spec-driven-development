# Implementation Plan: book-holds

## Overview

A guard first fixes today's checkout and return of a book with no queue. Then each task adds one hold behavior, in the order a book goes through: hold, refusal, keep, kept refusal, limit, expiry.

## Tasks

### 1. Keep checkout and return without a queue

_Requirements: 5.3_

- [ ] 1.1 Add `HoldTests` with the `setUp` of `LoanTests`
- [ ] 1.2 Write the guard test `test_no_queue_return_frees_book` (TC-15)

**Acceptance:** the guard passes on the current code.

### 2. Place a hold on a loaned book

_Requirements: 1.1, 1.2, 9.1_

- [ ] 2.1 Write failing tests `test_place_hold_*` (TC-1, TC-2)
- [ ] 2.2 Add `HOLD_DAYS = 3` and the `HoldQueue` dataclass
- [ ] 2.3 Add `_queues` and `_deadlines` to `Library`
- [ ] 2.4 Add `place_hold`: append the member to the queue
- [ ] 2.5 Add `holds`: return a copy of the queue and the deadline
- [ ] 2.6 Export `HoldQueue` from `lending`
- [ ] 2.7* Write property tests `test_place_hold_order_property` (P1)

**Acceptance:** `holds` shows the members in placement order, also for a member at the loan limit.

### 3. Refuse a hold that breaks a rule

_Requirements: 2.1, 3.1, 4.1, 9.3_

- [ ] 3.1 Write failing tests `test_invalid_hold_*` and `test_unknown_lookup` (TC-3, TC-4, TC-5, TC-6)
- [ ] 3.2 Add validation: the ISBN must be in the catalog, for `place_hold` and `holds`
- [ ] 3.3 Add validation: the member must not be in the queue
- [ ] 3.4 Add validation: the book must be on loan or have a deadline

**Acceptance:** each refusal raises `LoanError` with the message of Error Handling.

### 4. Keep a returned book for the first holder

_Requirements: 1.3, 5.1, 5.2, 9.2_

- [ ] 4.1 Write failing tests `test_keep_*` (TC-7, TC-8, TC-16)
- [ ] 4.2 In `return_book`, set the deadline to `today + HOLD_DAYS` when the queue is not empty
- [ ] 4.3 In `checkout`, remove the first hold and the deadline after the loan is created

**Acceptance:** a book returned on 2026-03-10 shows the deadline 2026-03-13, and the first holder can check it out.

### 5. Refuse checkout of a kept book

_Requirements: 6.1_

- [ ] 5.1 Write failing tests `test_kept_refuse_*` (TC-9, TC-18)
- [ ] 5.2 Add validation in `checkout`: a kept book goes only to the first holder
- [ ] 5.3 Run the kept check after the on-loan check and before the limit check
- [ ] 5.4* Write property tests `test_kept_refuse_property` (P2)

**Acceptance:** a member who is not first gets `book is kept for another member: isbn-1`.

### 6. Apply the loan limit to a held book

_Requirements: 8.1, 8.2_

- [ ] 6.1 Write failing tests `test_limit_hold_*` (TC-13, TC-14)
- [ ] 6.2 Remove the hold only after the limit check passes

**Acceptance:** a refused checkout keeps the hold, and holds do not count as loans.

### 7. Pass an uncollected book to the next holder

_Requirements: 7.1, 7.2, 7.3_

- [ ] 7.1 Write failing tests `test_expire_*` (TC-10, TC-11, TC-12, TC-17)
- [ ] 7.2 Add `_settle`: end each keep whose deadline is before `today`
- [ ] 7.3 Set the next deadline to old deadline + 1 + `HOLD_DAYS`
- [ ] 7.4 Remove the deadline when the queue is empty
- [ ] 7.5 Call `_settle` first in `place_hold`, `checkout` and `holds`

**Acceptance:** on 2026-03-14 the queue shows `["m2"]` with the deadline 2026-03-17.

### 8. Verify the full suite

- [ ] 8.1 Run all tests
- [ ] 8.2 Check that a book with no queue behaves as before (TC-15)

**Acceptance:** all tests pass.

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
    { "id": 6, "tasks": ["7"] },
    { "id": 7, "tasks": ["8"] }
  ],
  "details": {
    "1": {
      "kind": "guard",
      "design": ["Testing Strategy", "Blast Radius"],
      "files": ["tests/test_loans.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans -k test_no_queue"
    },
    "2": {
      "design": ["HOLD_DAYS", "Library.place_hold", "Library.holds", "Data Models", "Placing a Hold"],
      "files": ["src/lending/loans.py", "src/lending/__init__.py", "tests/test_loans.py"],
      "depends_on": ["1"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans -k test_place_hold"
    },
    "3": {
      "design": ["Placing a Hold", "Error Handling", "Library.holds"],
      "files": ["src/lending/loans.py", "tests/test_loans.py"],
      "depends_on": ["2"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans -k test_invalid_hold -k test_unknown_lookup"
    },
    "4": {
      "design": ["Library.return_book", "Returning a Book", "Checking Out a Kept Book", "Data Models"],
      "files": ["src/lending/loans.py", "tests/test_loans.py"],
      "depends_on": ["3"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans -k test_keep"
    },
    "5": {
      "design": ["Library.checkout", "Checking Out a Kept Book", "Error Handling"],
      "files": ["src/lending/loans.py", "tests/test_loans.py"],
      "depends_on": ["4"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans -k test_kept_refuse"
    },
    "6": {
      "design": ["Checking Out a Kept Book"],
      "files": ["src/lending/loans.py", "tests/test_loans.py"],
      "depends_on": ["5"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans -k test_limit_hold"
    },
    "7": {
      "design": ["Library._settle", "Ending Expired Keeps", "Key Decisions"],
      "files": ["src/lending/loans.py", "tests/test_loans.py"],
      "depends_on": ["6"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_loans -k test_expire"
    },
    "8": {
      "kind": "final",
      "design": ["Blast Radius"],
      "depends_on": ["1", "2", "3", "4", "5", "6", "7"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

## Notes

- All hold tests go in `HoldTests` in `tests/test_loans.py`, with the shared data of Testing Strategy.
- A test name starts with the prefix of its task, so that `verify` runs only that task's tests.

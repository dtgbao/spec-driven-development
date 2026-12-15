# Design Document: book-holds

## Overview

`Library` gets a hold queue per ISBN and the first day of the current reservation. Each call that takes `today` first moves expired reservations to the next member. `checkout` and `return_book` keep their signatures, and they reuse `LoanError` for each refusal.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Expiry trigger | `_settle(isbn, today)` at the start of `place_hold`, `checkout`, `hold_queue` | The code never reads the clock. No daily job to forget |
| Reservation state | First day of the reservation, per ISBN | The last day and the next start follow from it |
| Lookup result | `HoldQueue(members, ready_until)` | One call gives the queue and the last collection day |
| Guard order in `checkout` | Unknown, on loan, held for another, loan limit | The front member at the limit gets the limit message |

---

## Architecture

The change is in `Library` in `loans.py`. A book has three states.

```mermaid
stateDiagram-v2
    [*] --> Available
    Available --> OnLoan: checkout
    OnLoan --> Available: return_book, no holds
    OnLoan --> Reserved: return_book, 1 or more holds
    Reserved --> OnLoan: checkout by the front member
    Reserved --> Reserved: 3 days end, next hold exists
    Reserved --> Available: 3 days end, no next hold
```

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Constants | `src/lending/loans.py:8-10` | New `HOLD_DAYS = 3` |
| Library state | `src/lending/loans.py:36-39` | New `_holds` and `_ready` |
| Checkout | `src/lending/loans.py:44-54` | Settle, new guard, remove the collected hold |
| Return | `src/lending/loans.py:56-64` | Start a reservation when holds exist |
| Holds API | `src/lending/loans.py` | New `HoldQueue`, `place_hold`, `hold_queue`, `_settle`, `_on_loan` |
| Exports | `src/lending/__init__.py:2-4` | Export `HoldQueue` |
| Report | `src/lending/report.py:8-14` | None. It reads loans only |

### Alternatives Considered

#### Shape A: Holds inside `Library` (selected)

```python
class Library:
    def place_hold(self, member_id: str, isbn: str, today: date) -> None: ...
    def hold_queue(self, isbn: str, today: date) -> HoldQueue: ...
    def checkout(self, member_id: str, isbn: str, today: date) -> Loan: ...  # new guard
    def return_book(self, loan_id: int, today: date) -> Decimal: ...          # starts reservation
```

#### Shape B: A `Holds` class that wraps `Library`

```python
class Holds:
    def __init__(self, library: Library) -> None: ...
    def place(self, member_id: str, isbn: str, today: date) -> None: ...
    def checkout(self, member_id: str, isbn: str, today: date) -> Loan: ...
    def return_book(self, loan_id: int, today: date) -> Decimal: ...
    def queue(self, isbn: str, today: date) -> HoldQueue: ...
```

**Reason:** `Library.checkout` stays public, so a caller can take a reserved book past the wrapper. There are then two ways to check out, and one breaks the queue.

---

## Components and Interfaces

### `Library.place_hold(member_id: str, isbn: str, today: date) -> None`

It adds the member to the end of the hold queue of the book.

**Raises:** `LoanError` for an unknown book, an available book, or a second hold by the same member.

### `Library.hold_queue(isbn: str, today: date) -> HoldQueue`

It gives the desk the members in the queue and the last collection day.

**Raises:** `LoanError` for an unknown book.

### `Library.checkout(member_id: str, isbn: str, today: date) -> Loan`

The signature does not change. A reserved book goes only to the front member.

**Raises:** `LoanError` with one new message, when the book is held for another member.

### `Library.return_book(loan_id: int, today: date) -> Decimal`

The signature and the fee do not change. The return starts a reservation when the book has holds.

---

## Hold Queue Management

### Queue Order

Holds keep the order in which members placed them. The first hold is the front.

### Placing a Hold

When a member places a hold:

1. Check that the book is in the catalog
2. Process expired reservations
3. Check that the book is on loan or reserved
4. Check that the member has no hold on this book
5. Add the member to the end of the queue

### Last Collection Day

```python
last_day = self._ready[isbn] + timedelta(days=HOLD_DAYS - 1)
```

---

## Reservation Processing

### Creating Reservations

When a book is returned:

1. Set the return date and the fee, as before
2. If the queue is empty, do nothing (the book becomes available)
3. If the queue has a hold, store `today` as the first day of the reservation

### Processing Expired Reservations

Before each hold, checkout and lookup:

1. Check if the book has a reservation
2. If `today` is after the last collection day, end the reservation:
   - Remove the hold at the front
   - If a next hold exists, start its 3 days on the day after the last one
   - If the queue is empty, remove the reservation (the book becomes available)
3. Do step 2 again until the reservation is valid or the queue is empty

### Collecting a Reserved Book

When a member checks out a reserved book:

1. Check that the member is at the front of the queue
2. Check the loan limit and create the loan, as before
3. Remove the hold of the member
4. Remove the reservation

---

## Data Models

`Library` gets two dicts, and `loans.py` gets one constant and one result type. `Loan` does not change.

```python
from collections import deque

HOLD_DAYS = 3  # new


@dataclass(frozen=True)
class HoldQueue:  # new
    members: tuple[str, ...]  # front first
    ready_until: date | None  # last day of the reservation, else None


class Library:
    def __init__(self, catalog: Catalog) -> None:
        self.catalog = catalog
        self._loans: dict[int, Loan] = {}
        self._ids = count(1)
        self._holds: dict[str, deque[str]] = {}  # new: member_ids per ISBN
        self._ready: dict[str, date] = {}  # new: first day of the reservation per ISBN
```

---

## Error Handling

Each refusal raises `LoanError` before it changes a loan or a hold.

| Condition | Guard | Error message |
|-----------|-------|---------------|
| Hold on an unknown ISBN | `self.catalog.find(isbn) is None` | `"unknown isbn: {isbn}"` |
| Hold on an available book | `not self._on_loan(isbn) and isbn not in self._ready` | `"book is available: {isbn}"` |
| Second hold by one member | `member_id in queue` | `"hold already placed: {member_id} {isbn}"` |
| Checkout of a book reserved for another | `reserved and self._holds[isbn][0] != member_id` | `"book is held for another member: {isbn}"` |
| Front member at the loan limit | `len(active) >= MAX_LOANS` | `"loan limit reached: {member_id}"` |
| Lookup of an unknown ISBN | `self.catalog.find(isbn) is None` | `"unknown isbn: {isbn}"` |

---

## Testing Strategy

The new file `tests/test_holds.py` extends the `unittest` suite. All cases use the same setup:

- Ana (`m1`) has the book (`isbn-1`) on loan from 2026-03-01
- "Returned" means that Ana returns it on 2026-03-10
- Ben (`m2`), Cleo (`m3`) and Dan (`m4`) place holds, in this order

### Seams

- **S1** (small): `Library.hold_queue(isbn, today)`. Catches: wrong queue order, wrong last day, a missed expiry. Misses: who can check out.
- **S2** (small): `Library.checkout(member_id, isbn, today)`. Catches: a wrong member takes a reserved book, a wrong guard order. Misses: queue order.
- **S3** (small): `Library.place_hold(member_id, isbn, today)` refusals. Catches: a missing or wrong guard. Misses: the queue after a hold (S1).

### Unit Tests

Test the queue through `Library.hold_queue` (S1):

- **TC-1**: Ben places a hold → queue is Ben (1.1, 10.1)
- **TC-2**: Ben and Cleo place holds → queue is Ben, Cleo (1.3)
- **TC-3**: Cleo places a hold on 2026-03-11, when the book is reserved for Ben → queue is Ben, Cleo (1.2)
- **TC-4**: Ana places a hold on the book that Ana has → queue is Ana (1.4)
- **TC-9**: Ben has 3 loans and places a hold → queue is Ben (5.1)
- **TC-11**: Ben holds, book is returned → last collection day is 2026-03-12 (6.1, 10.2)

Test the checkout through `Library.checkout` (S2):

- **TC-10**: Ben has 2 loans and a hold, and checks out another book → loan is created (5.2)
- **TC-12**: Book is reserved for Ben, Cleo checks out on 2026-03-12 → "book is held for another member: isbn-1" (6.1, 7.1)
- **TC-13**: Book with no holds is returned, Ben checks out that day → loan is due 2026-03-24 (6.2)
- **TC-14**: Book is reserved for Ben, Ben checks out on 2026-03-12 → loan is due 2026-03-26 (8.1)
- **TC-16**: Book is reserved for Ben, who has 3 loans and checks out → "loan limit reached: m2" (8.3)

### Integration Tests

Test a full flow, then look up the queue (S1):

- **TC-8**: Ben collects the book, then places a new hold → queue is Ben (4.2)
- **TC-15**: Ben collects on 2026-03-11, Cleo is next → queue is Cleo, with no collection day (8.2)
- **TC-17**: Ben is refused at the loan limit, look up on 2026-03-12 → queue is Ben, last collection day is 2026-03-12 (8.4)
- **TC-18**: Ben does not collect, look up on 2026-03-13 → queue is Cleo, last collection day is 2026-03-15 (9.1, 9.2)
- **TC-21**: Ben and Cleo do not collect, look up on 2026-03-16 → queue is Dan, last collection day is 2026-03-18 (9.2)

Test who gets the book after a reservation ends (S2):

- **TC-19**: Cleo is next, Ben checks out on 2026-03-13 → "book is held for another member: isbn-1" (9.1)
- **TC-20**: No member is next, Cleo checks out on 2026-03-13 → loan is due 2026-03-27 (9.3)

### Edge Cases

Test each refused hold through `Library.place_hold` (S3):

- **TC-5**: Ben holds an available book → "book is available: isbn-2" (2.1)
- **TC-6**: Ben holds an unknown book → "unknown isbn: isbn-9" (3.1)
- **TC-7**: Ben holds the same book two times → "hold already placed: m2 isbn-1", queue is Ben (4.1)

Test lookups with no queue (S1):

- **TC-22**: Look up a book with no holds → queue is empty, with no collection day (10.3)
- **TC-23**: Look up an unknown book → "unknown isbn: isbn-9" (10.4)

### Blast Radius

**Safety fact:** A book with no holds checks out and returns as before the change.

**Proof:** TC-13

| Code | What can break |
|------|----------------|
| `src/lending/loans.py:47` | The move into `_on_loan` can change the "book is on loan" rule. No test covers it today |
| `src/lending/loans.py:49-51` | A new guard before the limit check can change the message for a member at the limit |
| `src/lending/loans.py:56-64` | The return value must stay the fee. `tests/test_loans.py:26-32` checks it |
| `src/lending/report.py:8-14` | None. Holds add no `Loan`, so `fees_on` and `on_loan` give the same figures |

---

## Correctness Properties

### Property 1: The hold queue keeps the placement order

For any list of distinct members who place holds on a book on loan, `hold_queue(isbn, today).members` equals that list.

**Validates: Requirements 1.1, 1.3, 10.1**

### Property 2: The reservation passes to the next hold every 3 days

For any n holds, return day r and day d with no checkout, where k = (d - r).days and 0 <= k < 3n, the front is hold number k // 3 and `ready_until` is r + 3 * (k // 3) + 2 days.

**Validates: Requirements 6.1, 9.1, 9.2, 10.2**

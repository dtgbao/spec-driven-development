# Design Document: book-holds

## Overview

The `Library` gets a hold queue per ISBN and a deadline per kept book. New methods place a hold and show the queue. `checkout` and `return_book` read and change the queue, and expired keeps end lazily on each call that takes `today`.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Expiry timing | Lazy, in each call that takes `today` | The library reads no clock, and no caller must run a daily job |
| First deadline | Return day + `HOLD_DAYS` (3), inclusive | Interview answer A: return 03-10, deadline 03-13 |
| Next deadline | Old deadline + 1 + `HOLD_DAYS` | The next holder gets 3 full days from the day after (7.1: 03-13 to 03-17) |
| Lookup date | `holds(isbn, today)` takes `today` | The queue that the desk reads must show expired keeps as ended |
| Hold store | Per-ISBN list in `Library` | One copy per title, so one queue per ISBN is enough |

---

## Architecture

The change is in `Library` in `loans.py`. A book has one of three states.

```mermaid
stateDiagram-v2
    Available --> OnLoan: checkout
    OnLoan --> Available: return_book, empty queue
    OnLoan --> Kept: return_book, queue not empty
    Kept --> OnLoan: checkout by first holder
    Kept --> Kept: deadline passes, next holder exists
    Kept --> Available: deadline passes, queue empty
```

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Library state | `src/lending/loans.py:36-39` | New `_queues` and `_deadlines` |
| Checkout | `src/lending/loans.py:44-54` | Kept check, hold removal |
| Return | `src/lending/loans.py:56-64` | Start a keep when the queue is not empty |
| Holds | `src/lending/loans.py` | New `HoldQueue`, `place_hold`, `holds`, `_settle` |
| Exports | `src/lending/__init__.py:4` | Add `HoldQueue` |
| Report | `src/lending/report.py:8-14` | None. It reads `loans()` only |
| Tests | `tests/test_loans.py:10` | New `HoldTests` class |

### Alternatives Considered

#### Shape A: Lazy expiry inside `Library` (selected)

```python
def place_hold(self, member_id: str, isbn: str, today: date) -> None
def holds(self, isbn: str, today: date) -> HoldQueue
def _settle(self, isbn: str, today: date) -> None  # ends expired keeps
```

#### Shape B: Daily sweep by the caller

```python
def place_hold(self, member_id: str, isbn: str) -> None
def holds(self, isbn: str) -> HoldQueue
def expire_holds(self, today: date) -> None  # desk runs it each morning
```

**Reason:** In Shape B a checkout before the sweep sees a stale keep, and the caller must remember a step. Shape A keeps one owner and one way.

---

## Components and Interfaces

### `HOLD_DAYS = 3`

A new constant next to `LOAN_DAYS`.

### `Library.place_hold(member_id: str, isbn: str, today: date) -> None`

Adds the member at the end of the queue for the book.

**Raises:** `unknown isbn`, `hold already placed`, `book is available`

### `Library.holds(isbn: str, today: date) -> HoldQueue`

Returns a copy of the queue and the deadline after `_settle`.

**Raises:** `unknown isbn`

### `Library.checkout(member_id: str, isbn: str, today: date) -> Loan`

Adds the kept check and the hold removal. The signature does not change.

**Raises:** the current errors, and `book is kept for another member`

### `Library.return_book(loan_id: int, today: date) -> Decimal`

Starts a keep when the book has a queue. The fee does not change.

### `Library._settle(isbn: str, today: date) -> None`

Ends each keep whose deadline is before `today`. `place_hold`, `checkout` and `holds` call it first.

---

## Hold Queue

### Ending Expired Keeps

`_settle` runs before each read of the hold state:

1. Read the deadline of the book
2. While a deadline exists and `today > deadline`:
   - Remove the first hold from the queue
   - If the queue is not empty, set deadline to old deadline + 1 + `HOLD_DAYS`
   - If the queue is empty, remove the deadline

A long gap ends many keeps in one call.

### Placing a Hold

`place_hold` checks in this order:

1. If the ISBN is not in the catalog, raise `unknown isbn`
2. Run `_settle`
3. If the member is in the queue, raise `hold already placed`
4. If the book is not on loan and has no deadline, raise `book is available`
5. Append the member to the queue

### Returning a Book

After `return_book` sets the fee:

1. If the queue is not empty, set deadline to `today + HOLD_DAYS`

### Checking Out a Kept Book

`checkout` keeps its first two checks, then:

1. Run `_settle`
2. If the book has a deadline and the member is not first in the queue, raise `book is kept for another member`
3. Run the current loan limit check
4. Create the loan
5. If the book had a deadline, remove the first hold and the deadline

The limit check runs before step 5, so a refused checkout keeps the hold (8.1).

---

## Data Models

`Library` gets two private stores, and `holds` returns a new type.

```python
@dataclass
class HoldQueue:
    members: list[str]      # new: member IDs in queue order
    deadline: date | None   # new: set while the book is kept for members[0]

class Library:
    _queues: dict[str, list[str]]   # new: ISBN -> member IDs in queue order
    _deadlines: dict[str, date]     # new: ISBN -> deadline of the kept book
```

---

## Error Handling

All errors are `LoanError`, as today.

| Condition | Guard | Error message |
|-----------|-------|---------------|
| Hold on unknown book | `catalog.find(isbn) is None` | `"unknown isbn: {isbn}"` |
| Second hold by a member | `member_id in queue` | `"hold already placed: {member_id} {isbn}"` |
| Hold on available book | not on loan and `isbn not in _deadlines` | `"book is available: {isbn}"` |
| Checkout of a book kept for another | `isbn in _deadlines and queue[0] != member_id` | `"book is kept for another member: {isbn}"` |
| Lookup of unknown book | `catalog.find(isbn) is None` | `"unknown isbn: {isbn}"` |

---

## Migration and Compatibility

Current signatures do not change. `checkout` raises one new error, only for a kept book. Holds are in memory, like loans.

---

## Testing Strategy

A new `HoldTests` class in `tests/test_loans.py` uses the same `setUp` as `LoanTests`. All cases share this data:

- Catalog has `isbn-1` to `isbn-5`
- Member m0 checks out `isbn-1` on 2026-03-01
- Return day of `isbn-1` is 2026-03-10

### Seams

- **S1**: `Library` public methods `place_hold`, `checkout`, `return_book`, `holds`. Catches: queue order, deadline dates, kept refusal, limit order, export of `HoldQueue`. Misses: state shared between `Library` objects.

### Unit Tests

Test one operation at a time through `Library` (S1):

- **TC-1**: m1, m2, m3 place holds on `isbn-1` in that order → members `["m1", "m2", "m3"]`, deadline `None` (1.1, 9.1)
- **TC-2**: m1 has `isbn-2`, `isbn-3`, `isbn-4` on loan and places a hold on `isbn-1` → members `["m1"]` (1.2)
- **TC-3**: m0 returns `isbn-1` with no queue, then m1 places a hold on it → `book is available: isbn-1` (2.1)
- **TC-4**: m1 places a hold on `isbn-9` → `unknown isbn: isbn-9` (3.1)
- **TC-5**: m1 places a hold on `isbn-1` two times → `hold already placed: m1 isbn-1` (4.1)
- **TC-6**: Desk looks up holds on `isbn-9` → `unknown isbn: isbn-9` (9.3)

### Integration Tests

Test a flow of many steps through `Library` (S1):

- **TC-7**: m1, m2 hold `isbn-1`, m0 returns it → on 2026-03-10, members `["m1", "m2"]`, deadline 2026-03-13 (5.1, 9.2)
- **TC-8**: After TC-7, m1 checks out `isbn-1` on 2026-03-13 → loan created; members `["m2"]`, deadline `None` (5.2)
- **TC-9**: After TC-7, m2 checks out `isbn-1` on 2026-03-11 → `book is kept for another member: isbn-1` (6.1)
- **TC-10**: After TC-7, desk looks up holds on 2026-03-14 → members `["m2"]`, deadline 2026-03-17 (7.1)
- **TC-11**: After TC-7, m1 checks out `isbn-1` on 2026-03-14 → `book is kept for another member: isbn-1` (7.2)
- **TC-12**: m1 holds `isbn-1`, m0 returns it, m3 checks it out on 2026-03-14 → loan created (7.3)
- **TC-13**: m1 holds `isbn-1` and has 3 loans; m0 returns it; m1 checks it out on 2026-03-11 → `loan limit reached: m1`; members `["m1"]` (8.1)
- **TC-14**: m1 holds `isbn-1` and has 2 loans; m1 checks out `isbn-4` → loan created (8.2)
- **TC-15**: m0 returns `isbn-1` with no queue; m3 checks it out on 2026-03-10 → loan created (5.3)

### Edge Cases

Test the boundaries through `Library` (S1):

- **TC-16**: m1 holds `isbn-1`, m0 returns it, m2 places a hold on 2026-03-11 → members `["m1", "m2"]`, deadline 2026-03-13 (1.3)
- **TC-17**: After TC-7, nobody collects; desk looks up holds on 2026-03-18 → members `[]`, deadline `None` (7.1, 7.3)
- **TC-18**: After TC-7, m3 checks out `isbn-1` on 2026-03-13 → `book is kept for another member: isbn-1` (6.1)

### Blast Radius

**Safety fact:** A book with no queue goes through `checkout` and `return_book` as before.

**Proof:** TC-15

| Code | What can break |
|------|----------------|
| `src/lending/loans.py:47-48` | The on-loan check must still run before `_settle` and the kept check |
| `src/lending/loans.py:49-51` | The limit check now runs after the kept check, so a kept book gives the kept error first |
| `src/lending/loans.py:62-64` | `return_book` must still return the fee |
| `src/lending/report.py:10-14` | Nothing. Holds create no loans |

---

## Correctness Properties

### Property 1: The queue keeps placement order

For any list of distinct members that place holds on a loaned book, `holds` returns the members in placement order.

**Validates: Requirements 1.1, 9.1**

### Property 2: Only the first holder can check out a kept book

For any queue and any day from the return day to the deadline, a checkout by a member who is not first raises `book is kept for another member`.

**Validates: Requirements 6.1**

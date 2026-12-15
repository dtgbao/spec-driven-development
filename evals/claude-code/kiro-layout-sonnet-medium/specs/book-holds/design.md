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

### `Library._settle(isbn: str, today: date) -> None`

It ends each reservation whose last day is before `today`, and passes the book to the next hold.

```python
def _settle(self, isbn: str, today: date) -> None:
    start = self._ready.get(isbn)
    while start is not None and today >= start + timedelta(days=HOLD_DAYS):
        queue = self._holds[isbn]
        queue.popleft()
        start = start + timedelta(days=HOLD_DAYS) if queue else None
    if start is None:
        self._ready.pop(isbn, None)
    else:
        self._ready[isbn] = start
```

### `Library._on_loan(isbn: str) -> bool`

It moves the test of `checkout` line 47 into a helper, so that `place_hold` uses the same rule.

```python
def _on_loan(self, isbn: str) -> bool:
    return any(l.isbn == isbn and l.returned is None for l in self._loans.values())
```

### `Library.place_hold(member_id: str, isbn: str, today: date) -> None`

It adds the member to the end of the queue.

```python
def place_hold(self, member_id: str, isbn: str, today: date) -> None:
    if self.catalog.find(isbn) is None:
        raise LoanError(f"unknown isbn: {isbn}")
    self._settle(isbn, today)
    if not self._on_loan(isbn) and isbn not in self._ready:
        raise LoanError(f"book is available: {isbn}")
    queue = self._holds.setdefault(isbn, deque())
    if member_id in queue:
        raise LoanError(f"hold already placed: {member_id} {isbn}")
    queue.append(member_id)
```

### `Library.checkout(member_id: str, isbn: str, today: date) -> Loan`

The guards keep their order. A settle step and one guard come in, and a collected hold goes out.

```python
def checkout(self, member_id: str, isbn: str, today: date) -> Loan:
    if self.catalog.find(isbn) is None:
        raise LoanError(f"unknown isbn: {isbn}")
    self._settle(isbn, today)                                    # new
    if self._on_loan(isbn):
        raise LoanError(f"book is on loan: {isbn}")
    reserved = isbn in self._ready                               # new
    if reserved and self._holds[isbn][0] != member_id:           # new
        raise LoanError(f"book is held for another member: {isbn}")
    active = [l for l in self._loans.values() if l.member_id == member_id and l.returned is None]
    if len(active) >= MAX_LOANS:
        raise LoanError(f"loan limit reached: {member_id}")
    loan = Loan(next(self._ids), member_id, isbn, today, today + timedelta(days=LOAN_DAYS))
    self._loans[loan.id] = loan
    if reserved:                                                 # new
        self._holds[isbn].popleft()
        del self._ready[isbn]
    return loan
```

### `Library.return_book(loan_id: int, today: date) -> Decimal`

After it sets `returned` and `fee`, it adds one step before `return loan.fee`.

```python
    if self._holds.get(loan.isbn):
        self._ready[loan.isbn] = today
```

### `Library.hold_queue(isbn: str, today: date) -> HoldQueue`

It gives the desk the queue on one day.

```python
def hold_queue(self, isbn: str, today: date) -> HoldQueue:
    if self.catalog.find(isbn) is None:
        raise LoanError(f"unknown isbn: {isbn}")
    self._settle(isbn, today)
    start = self._ready.get(isbn)
    last = start + timedelta(days=HOLD_DAYS - 1) if start else None
    return HoldQueue(tuple(self._holds.get(isbn, ())), last)
```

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

The new file `tests/test_holds.py` uses `unittest`, as `tests/test_loans.py` does. The `setUp` adds isbn-1 to isbn-5, and `m1` checks out isbn-1 on 2026-03-01. "Returned" means `m1` returns isbn-1 on 2026-03-10.

### Seams

- **S1**: `Library.hold_queue(isbn, today)`. Catches: wrong queue order, wrong last day, a missed expiry. Misses: who can check out.
- **S2**: `Library.checkout(member_id, isbn, today)`. Catches: a wrong member takes a reserved book, a wrong guard order. Misses: queue order.
- **S3**: `Library.place_hold(member_id, isbn, today)` refusals. Catches: a missing or wrong guard. Misses: the queue after a hold (S1).

### Test Cases

| ID | Seam | Scenario | Expected | Criteria |
|----|------|----------|----------|----------|
| TC-1 | S1 | m2 holds isbn-1 on 2026-03-01 | `members == ("m2",)` | 1.1, 10.1 |
| TC-2 | S1 | m2, then m3, hold isbn-1 on 2026-03-01 | `members == ("m2", "m3")` | 1.3 |
| TC-3 | S1 | m2 holds; returned; m3 holds on 2026-03-11 | `members == ("m2", "m3")` | 1.2 |
| TC-4 | S1 | m1 holds isbn-1, which m1 has on loan | `members == ("m1",)` | 1.4 |
| TC-5 | S3 | m2 holds isbn-2 on 2026-03-01 | `LoanError("book is available: isbn-2")` | 2.1 |
| TC-6 | S3 | m2 holds isbn-9 on 2026-03-01 | `LoanError("unknown isbn: isbn-9")` | 3.1 |
| TC-7 | S3 | m2 holds isbn-1 two times on 2026-03-01 | `LoanError("hold already placed: m2 isbn-1")`, `members == ("m2",)` | 4.1 |
| TC-8 | S1 | m2 holds; returned; on 2026-03-10 m2 checks out isbn-1, then holds it | `members == ("m2",)` | 4.2 |
| TC-9 | S1 | m2 checks out isbn-2 to isbn-4, then holds isbn-1 | `members == ("m2",)` | 5.1 |
| TC-10 | S2 | m2 checks out isbn-2 and isbn-3, holds isbn-1, checks out isbn-5 | Loan for m2, isbn-5 | 5.2 |
| TC-11 | S1 | m2 holds; returned; look up on 2026-03-10 | `ready_until == date(2026, 3, 12)` | 6.1, 10.2 |
| TC-12 | S2 | m2 holds; returned; m3 checks out isbn-1 on 2026-03-12 | `LoanError("book is held for another member: isbn-1")` | 6.1, 7.1 |
| TC-13 | S2 | No hold; returned; m2 checks out isbn-1 on 2026-03-10 | Loan for m2, due 2026-03-24 | 6.2 |
| TC-14 | S2 | m2 holds; returned; m2 checks out isbn-1 on 2026-03-12 | Loan for m2, due 2026-03-26 | 8.1 |
| TC-15 | S1 | m2, m3 hold; returned; m2 checks out on 2026-03-11; look up that day | `members == ("m3",)`, `ready_until is None` | 8.2 |
| TC-16 | S2 | m2 holds, checks out isbn-2 to isbn-4; returned; m2 checks out isbn-1 | `LoanError("loan limit reached: m2")` | 8.3 |
| TC-17 | S1 | After TC-16, look up on 2026-03-12 | `members == ("m2",)`, `ready_until == date(2026, 3, 12)` | 8.4 |
| TC-18 | S1 | m2, m3 hold; returned; look up on 2026-03-13 | `members == ("m3",)`, `ready_until == date(2026, 3, 15)` | 9.1, 9.2 |
| TC-19 | S2 | m2, m3 hold; returned; m2 checks out isbn-1 on 2026-03-13 | `LoanError("book is held for another member: isbn-1")` | 9.1 |
| TC-20 | S2 | m2 holds; returned; m3 checks out isbn-1 on 2026-03-13 | Loan for m3, due 2026-03-27 | 9.3 |
| TC-21 | S1 | m2, m3, m4 hold; returned; look up on 2026-03-16 | `members == ("m4",)`, `ready_until == date(2026, 3, 18)` | 9.2 |
| TC-22 | S1 | Look up isbn-2 on 2026-03-01 | `members == ()`, `ready_until is None` | 10.3 |
| TC-23 | S1 | Look up isbn-9 on 2026-03-01 | `LoanError("unknown isbn: isbn-9")` | 10.4 |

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

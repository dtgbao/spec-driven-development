# Design Document: place-hold-on-book

## Overview
`Library` gets one new store, `_holds`: for each ISBN, the member IDs that hold the book, in call order. A new method `Library.place_hold` adds to this store. `Library.checkout` works out the hold state for its `today` from the store and from the return day of the last loan of the book, refuses a book that is kept for another member, and removes the used and passed holds after it creates the loan.

## Architecture
The change is in one module, `src/lending/loans.py`. `return_book` does not change: its `returned` date is the start of the first pickup window. One private helper, `_hold_state`, is the only code that works out the hold state. `place_hold` and `checkout` both call it.

```
place_hold ──┐
             ├──> _hold_state(isbn, today) ──reads──> _holds[isbn], _loans (last loan of isbn)
checkout ────┘
```

## Systems Touched
| System | File | Change |
|---|---|---|
| Constants | `src/lending/loans.py:8-10` | New `PICKUP_DAYS = 3` |
| `Library.__init__` | `src/lending/loans.py:36-39` | New field `_holds` |
| `Library.checkout` | `src/lending/loans.py:44-54` | The on-loan check at line 47-48 becomes a call to `_hold_state`. After the loan is stored (line 53), the used and passed holds are removed |
| `Library.place_hold` | `src/lending/loans.py` (new, after line 54) | New public method |
| `Library._hold_state` | `src/lending/loans.py` (new) | New private helper |
| `Library.return_book` | `src/lending/loans.py:56-64` | None. It sets `loan.returned`, and `_hold_state` reads it |
| `Library.loans` | `src/lending/loans.py:41-42` | None. It returns loans only |
| Catalog | `src/lending/catalog.py:20-21` | None. `place_hold` calls `find` |
| Report | `src/lending/report.py:8-14` | None. `on_loan` counts loans with `returned is None`. A kept book has no such loan, so it is not counted |
| Exports | `src/lending/__init__.py:4` | None. No new type |
| Tests | `tests/test_holds.py` (new) | New `unittest` file with the test cases below |
| README | `README.md` | None |

## Alternatives Considered
### Shape A: Derived hold state, one queue per book (selected)
The store holds only the call order. Each call works out the state for its `today`.

```python
PICKUP_DAYS = 3

class Library:
    _holds: dict[str, list[str]]          # isbn -> member IDs, in call order

    def place_hold(self, member_id: str, isbn: str, today: date) -> None: ...
    def checkout(self, member_id: str, isbn: str, today: date) -> Loan: ...
    def _hold_state(self, isbn: str, today: date) -> tuple[str, int]: ...
```

### Shape B: Stored windows on a Hold record, moved forward on each call
`return_book` writes the window of the first holder. Each later call compares `today` with the stored window and moves the window to the next holder.

```python
@dataclass
class Hold:
    member_id: str
    isbn: str
    placed: int                           # call counter
    kept_from: date | None = None
    kept_until: date | None = None

class Library:
    _holds: list[Hold]

    def place_hold(self, member_id: str, isbn: str, today: date) -> Hold: ...
    def return_book(self, loan_id: int, today: date) -> Decimal: ...   # writes kept_from, kept_until
    def _advance(self, isbn: str, today: date) -> None: ...            # moves the window forward
```

**Reason:** Shape B stores the return day twice, in `Loan.returned` and in `Hold.kept_from`, so two owners must agree. The window changes in two ways: `return_book` writes it and `_advance` moves it. A call with a `today` before an earlier call (interview Q8) can move a window forward that a later call then needs back. Shape B also adds a public type and changes `return_book`. Shape A has one owner for each piece of state, one way to work out the window, and callers know only `place_hold`.

## Key Decisions
- The hold state is worked out on each call from `today`. There is no expiry call (interview Q7).
- The queue order is the call order. The `today` of `place_hold` does not change the order (interview Q8).
- A book that has holds counts as on loan on each day before its return day. This makes criterion 2.6 hold. A book with no hold keeps the old behavior: any `today` can check it out after its return.
- A member whose hold passed on (criterion 3.2) has no hold in the queue. That member can place a new hold, which goes to the end of the queue (criteria 1.3 and 1.7).

## Components and Interfaces
### `Library._hold_state`
```python
def _hold_state(self, isbn: str, today: date) -> tuple[str, int]:
```
Result: `(status, index)`. `status` is `"loan"`, `"kept"` or `"shelf"`. The live holds are `self._holds.get(isbn, [])[index:]`.

Algorithm:
1. `queue = self._holds.get(isbn, [])`. `loans = [l for l in self._loans.values() if l.isbn == isbn]`.
2. If a loan in `loans` has `returned is None`, return `("loan", 0)`.
3. If `loans` is empty or `queue` is empty, return `("shelf", len(queue))`.
4. `back = loans[-1].returned`. The last loan in `_loans` is the last loan of the book, because `_loans` keeps insertion order and `checkout` is the only writer (`loans.py:53`).
5. `days = (today - back).days`. If `days < 0`, return `("loan", 0)`.
6. `k = days // PICKUP_DAYS`. If `k < len(queue)`, return `("kept", k)`. The book is kept for `queue[k]`.
7. Return `("shelf", len(queue))`.

Example: return on 2026-03-15, `queue = ["m1", "m2"]`. 03-15 to 03-17 give `("kept", 0)`. 03-18 to 03-20 give `("kept", 1)`. 03-21 and later give `("shelf", 2)`. 03-14 gives `("loan", 0)`.

Errors: none.

### `Library.place_hold`
```python
def place_hold(self, member_id: str, isbn: str, today: date) -> None:
```
Checks, in this order. Each failure raises `LoanError` and changes no state.
1. `self.catalog.find(isbn) is None`: `f"unknown isbn: {isbn}"`.
2. A loan with this `isbn`, this `member_id` and `returned is None` exists: `f"member has this book on loan: {member_id}"`.
3. `status, index = self._hold_state(isbn, today)`. `member_id` is in `queue[index:]`: `f"member already holds this book: {member_id}"`.
4. `status == "shelf"`: `f"book is on the shelf: {isbn}"`.

Result: `self._holds.setdefault(isbn, []).append(member_id)`. Returns `None`.

### `Library.checkout`
```python
def checkout(self, member_id: str, isbn: str, today: date) -> Loan:
```
Checks, in this order. Each failure raises `LoanError` and changes no state.
1. Unknown ISBN: `f"unknown isbn: {isbn}"`. Unchanged (`loans.py:45-46`).
2. `status, index = self._hold_state(isbn, today)`. `status == "loan"`: `f"book is on loan: {isbn}"`. This replaces `loans.py:47-48` and keeps its message.
3. `status == "kept"` and `queue[index] != member_id`: `f"book is kept for another member: {isbn}"`.
4. The member has `MAX_LOANS` active loans: `f"loan limit reached: {member_id}"`. Unchanged (`loans.py:49-51`). Holds are not counted.

Result: the loan is created and stored as today (`loans.py:52-53`). Then, if `self._holds.get(isbn)` is not empty, `self._holds[isbn] = queue[index + 1:]`. For `"kept"` this removes the holds that passed and the hold of the member. For `"shelf"` `index == len(queue)`, so this removes all holds, which all passed. Returns the `Loan`.

### `Library.return_book`
Unchanged. The `today` that it writes to `loan.returned` is the first day of the first pickup window.

## Data Models
| Field | Type | Default | Owner |
|---|---|---|---|
| `Library._holds` | `dict[str, list[str]]` (ISBN to member IDs in call order) | `{}` | `Library`. Only `place_hold` appends and only `checkout` removes |
| `PICKUP_DAYS` | `int` module constant in `loans.py` | `3` | `loans.py` |

The kept member, the pickup window and the on-the-shelf state are not stored. `_hold_state` works them out from `_holds` and `Loan.returned`.

## Error Handling
| Condition | Response |
|---|---|
| `place_hold` with an ISBN not in the catalog | `LoanError("unknown isbn: <isbn>")` |
| `place_hold` by the member who has the book on loan | `LoanError("member has this book on loan: <member_id>")` |
| `place_hold` by a member who is in the hold queue on `today` (`queue[index:]`) | `LoanError("member already holds this book: <member_id>")` |
| `place_hold` on a book that is on the shelf on `today` | `LoanError("book is on the shelf: <isbn>")` |
| `checkout` of a book with an active loan, or of a held book on a day before its return day | `LoanError("book is on loan: <isbn>")` |
| `checkout` of a book kept for another member on `today` | `LoanError("book is kept for another member: <isbn>")` |
| `checkout` by the kept member who has 3 active loans | `LoanError("loan limit reached: <member_id>")`. The hold stays, so the book stays kept for the rest of the window |

## Migration and Compatibility
- New public method `Library.place_hold`. The exports in `src/lending/__init__.py:4` do not change.
- `checkout` raises two new conditions only when the book has holds. A book with no hold behaves as before.
- No stored data. All state stays in memory.

## Blast Radius
### Risks
- `src/lending/loans.py:47` The on-loan check moves into `_hold_state`. A fault there can refuse the checkout of a book that nobody holds, which the existing tests in `tests/test_loans.py:17-38` and `tests/test_report.py:18-25` use. Step 3 of `_hold_state` returns `"shelf"` for an empty queue before it reads any date.
- `src/lending/loans.py:53` `_hold_state` takes the return day from the last loan in `_loans`. If a later change writes `_loans` out of insertion order, the window starts on the wrong day.
- `src/lending/loans.py:52-53` The prune runs after the loan is stored. If the prune runs before a refusal, a refused checkout by the kept member at the limit loses the hold (criterion 4.3). The prune must run only after all checks pass.

### Cleared
- `src/lending/loans.py:56-64` `return_book` does not change. Fees and double-return errors stay the same.
- `src/lending/report.py:8-14` `fees_on` and `on_loan` read only loans. A kept book has no active loan, so `on_loan` does not count it, which agrees with the glossary: a kept book is not on loan.
- `src/lending/loans.py:49-51` The limit counts only `_loans`. Holds are in `_holds`, so they are not counted (criterion 4.1).
- `src/lending/__init__.py:4` No new type, so the exports do not change.

**Safety fact:** When no member holds a book, `checkout` creates a loan for any `today` after the book is returned, also a `today` before the return day, as it does today.
**Proof:** TC-8

## Testing Strategy
### Seams
- **S1**: `Library.place_hold`, `Library.checkout` and `Library.return_book`, in a new `tests/test_holds.py` with the `setUp` of `tests/test_loans.py:11-15` (books `isbn-1` to `isbn-5`). This is the seam that `tests/test_loans.py` uses today. Catches: wrong queue order, wrong window days, a book kept for the wrong member, holds that stay after a checkout, holds counted toward the limit, wrong error. Misses: error message words that a test does not assert, and effects on `report.py`.
- **S2**: the full suite, `PYTHONPATH=src python3 -m unittest discover -s tests`. Catches: a change in the old behavior of `checkout`, `return_book`, `fees_on` and `on_loan`. Misses: hold behavior.

### Test Cases
All dates are in 2026. In each case, `m0` checks out `isbn-1` on 03-01 first (due 03-15), unless the case says other.

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-1 | S1 | `m1` `place_hold` isbn-1 on 03-05. `m2` `place_hold` isbn-1 on 03-03. `m0` returns on 03-15. `m2` checks out isbn-1 on 03-15. Then `m1` checks out isbn-1 on 03-15 | `m2`: `LoanError("book is kept for another member: isbn-1")`. `m1`: a `Loan` with `member_id "m1"`, `start 03-15`, `due 03-29` | 1.1, 2.1, 2.3 |
| TC-2 | S1 | `m1` `place_hold` on 03-02. `m0` returns on 03-15. `m2` `place_hold` on 03-16. `m2` checks out on 03-18 | `place_hold` of `m2` returns `None`. Checkout: a `Loan` with `member_id "m2"`, `start 03-18` | 1.3 |
| TC-3 | S1 | `m1` `place_hold` `isbn-9` on 03-01 | `LoanError("unknown isbn: isbn-9")` | 1.4 |
| TC-4 | S1 | `m0` returns on 03-15, no hold. `m1` `place_hold` isbn-1 on 03-16. `m1` `place_hold` isbn-2 on 03-16. `m2` checks out isbn-1 on 03-16 | Both holds: `LoanError("book is on the shelf: isbn-1")` and `LoanError("book is on the shelf: isbn-2")`. Checkout: a `Loan` with `member_id "m2"` | 1.5, 1.8 |
| TC-5 | S1 | `m0` `place_hold` isbn-1 on 03-02 | `LoanError("member has this book on loan: m0")` | 1.6 |
| TC-6 | S1 | `m1` `place_hold` on 03-02. `m1` `place_hold` on 03-03. `m0` returns on 03-15. `m1` `place_hold` on 03-16 | Second and third call: `LoanError("member already holds this book: m1")` | 1.7 |
| TC-7 | S1 | `m1` `place_hold` on 03-02. `m2` on 03-03. `m2` on 03-04 (refused). `m0` on 03-05 (refused). `m3` on 03-06. `m0` returns on 03-15. `m3` checks out on 03-21 | A `Loan` with `member_id "m3"`, `start 03-21`. With a refused hold in the queue, `m3` gets the book on 03-24 or later | 1.8 |
| TC-8 | S1 | `m0` returns on 03-15, no hold. `m2` checks out isbn-1 on 03-14 | A `Loan` with `member_id "m2"`, `start 03-14`, `due 03-28` | 2.2 |
| TC-9 | S1 | `m1` `place_hold` on 03-02. `m0` returns on 03-15. `m2` checks out on 03-16 | `LoanError("book is kept for another member: isbn-1")` | 2.4 |
| TC-10 | S1 | `m1` `place_hold` on 03-02. `m2` on 03-03. `m0` returns on 03-15. `m1` checks out on 03-16 and returns on 03-20. `m1` checks out on 03-20. Then `m2` checks out on 03-20 | `m1` on 03-20: `LoanError("book is kept for another member: isbn-1")`. `m2`: a `Loan` with `member_id "m2"`, `start 03-20` | 2.5 |
| TC-11 | S1 | `m1` `place_hold` on 03-02. `m0` returns on 03-15. `m1` checks out on 03-14. Then `m1` checks out on 03-15 | 03-14: `LoanError("book is on loan: isbn-1")`. 03-15: a `Loan` with `member_id "m1"` | 2.6 |
| TC-12 | S1 | `m1` `place_hold` on 03-02. `m0` returns on 03-15. `m1` checks out on 03-17 | A `Loan` with `member_id "m1"`, `start 03-17`, `due 03-31` | 3.1 |
| TC-13 | S1 | `m1` `place_hold` on 03-02. `m0` returns on 03-15. `m3` checks out on 03-18 and returns on 03-20. `m4` checks out on 03-20 | `m3`: a `Loan` with `member_id "m3"`. `m4`: a `Loan` with `member_id "m4"`, `start 03-20` | 3.2, 3.5 |
| TC-14 | S1 | `m1` `place_hold` on 03-02. `m2` on 03-03. `m3` on 03-04. `m0` returns on 03-15. `m1` checks out on 03-18. `m3` checks out on 03-20. Then `m3` checks out on 03-21 | `m1`: `LoanError("book is kept for another member: isbn-1")`. `m3` on 03-20: `LoanError("book is kept for another member: isbn-1")`. `m3` on 03-21: a `Loan` with `member_id "m3"` | 3.3, 3.4 |
| TC-15 | S1 | `m1` `place_hold` on 03-02. `m2` on 03-03. `m0` returns on 03-15. `m2` checks out on 03-18 | A `Loan` with `member_id "m2"`, `start 03-18` | 3.3 |
| TC-16 | S1 | `m1` checks out isbn-2 and isbn-3 on 03-01. `m1` `place_hold` isbn-1 on 03-02. `m1` checks out isbn-4 on 03-02 | A `Loan` with `member_id "m1"`, `isbn "isbn-4"`, `due 03-16` | 4.1 |
| TC-17 | S1 | `m1` checks out isbn-2, isbn-3 and isbn-4 on 03-01. `m1` `place_hold` isbn-1 on 03-02. `m0` returns on 03-15. `m1` checks out isbn-1 on 03-15. `m2` checks out isbn-1 on 03-16. `m1` returns isbn-2 on 03-16. `m1` checks out isbn-1 on 03-17 | `place_hold`: `None`. 03-15: `LoanError("loan limit reached: m1")`. `m2`: `LoanError("book is kept for another member: isbn-1")`. 03-17: a `Loan` with `member_id "m1"`, `isbn "isbn-1"` | 1.2, 4.2, 4.3 |
| TC-18 | S2 | `PYTHONPATH=src python3 -m unittest discover -s tests` | Exit 0. The 7 old tests pass | 2.2 |

## Correctness Properties
### Property 1: Holders get the book in call order, 3 days each
*For any* number n from 1 to 5 of distinct members who place holds on `isbn-1` while `m0` has it on loan, with any `today` from 03-01 to 03-14 in each call, and a return on any day R from 03-15 to 03-31: on each day from R + 3i through R + 3i + 2 (0 ≤ i < n), a checkout by the member of call i creates a loan, and a checkout by each other member raises `LoanError`. On day R + 3n, a checkout by any member creates a loan. Each checkout runs on a new `Library` with the same calls.
**Validates: Requirements 1.1, 2.1, 2.3, 2.4, 3.1, 3.2, 3.3, 3.4, 3.5**

### Property 2: A refused call changes nothing
*For any* sequence of `place_hold` and `checkout` calls, and one more call in it that raises `LoanError`, each later call gives the same result as in the same sequence without the refused call.
**Validates: Requirements 1.8, 4.3**

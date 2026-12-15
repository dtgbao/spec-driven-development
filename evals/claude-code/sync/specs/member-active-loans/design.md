# Design Document: member-active-loans

## Overview

Add one read-only method, `Library.active_loans(member_id)`. It selects the loans of the member with `returned is None` from `Library._loans` and returns a new list, sorted by `due` ascending, then by `id` descending. No other code changes.

## Architecture

One module changes: `src/lending/loans.py`. The new method is next to `Library.loans()` (`src/lending/loans.py:41`), and it reads the same state, `Library._loans` (`src/lending/loans.py:38`). One new test file holds the tests.

## Systems Touched

| System | File | Change |
|---|---|---|
| Loans | `src/lending/loans.py:41` | New method `Library.active_loans` after `loans()` |
| Checkout | `src/lending/loans.py:49` | None. Its inline active list stays (out of scope) |
| Report | `src/lending/report.py:13` | None. `on_loan` keeps its inline rule (out of scope) |
| Public API | `src/lending/__init__.py:4` | None. `Library` and `Loan` are exported now. There is no new public name |
| Tests | `tests/test_active_loans.py` | New file |
| Existing tests | `tests/test_loans.py:20`, `tests/test_report.py:23` | None |

## Alternatives Considered

### Shape A: method on `Library` (selected)

```python
class Library:
    def active_loans(self, member_id: str) -> list[Loan]: ...
```

### Shape B: free function in `report.py`

```python
# src/lending/report.py
def member_loans(library: Library, member_id: str) -> list[Loan]: ...
```

**Reason:** `Library` owns the loan state and the loan rules (`checkout`, `return_book`). `report.py` holds end-of-day figures for the evening cash check (`src/lending/report.py:1`), not desk queries. With Shape B, the clerk must know a second module for a loan query, and the "active" rule moves farther from its owner.

## Components and Interfaces

### `Library.active_loans`

```python
def active_loans(self, member_id: str) -> list[Loan]:
    active = [l for l in self._loans.values() if l.member_id == member_id and l.returned is None]
    return sorted(active, key=lambda l: (l.due, -l.id))
```

- **Preconditions:** none. Any string is a valid `member_id`. The method does not validate the member.
- **Result:** a new `list[Loan]`. It holds each loan with `member_id == member_id` and `returned is None`, ordered by `due` ascending, then by `id` descending. The list holds the same `Loan` objects that `loans()` returns (`src/lending/loans.py:42`), not copies.
- **Errors:** none. The method raises no `LoanError`.
- The method takes no date and reads no clock.
- The method does not change `_loans` and does not change a `Loan`. Use `sorted()`, which makes a new list.

## Data Models

No new field and no new state. `Library._loans: dict[int, Loan]` (`src/lending/loans.py:38`) stays the one owner of the loans. `active_loans` only reads it.

## Error Handling

| Condition | Response |
|---|---|
| Member id is on no loan | Return `[]`. No `LoanError` |
| Each loan of the member is returned | Return `[]`. No `LoanError` |
| Library has no loan | Return `[]`. No `LoanError` |

## Blast Radius

### Risks

- `src/lending/loans.py:38` A sort that writes back into `_loans` (for example, a rebuilt dict in due order) changes the order of `loans()` (`src/lending/loans.py:42`). `report.fees_on` and `report.on_loan` read `loans()` (`src/lending/report.py:10,14`).

### Cleared

- `src/lending/loans.py:49` `checkout` keeps its own inline active list. The design does not change it, so the 3-loan limit and `test_loan_limit` (`tests/test_loans.py:20`) stay as they are.
- `src/lending/report.py:14` `on_loan` keeps its inline rule. `test_on_loan_counts_active_loans` (`tests/test_report.py:23`) stays as it is.
- `src/lending/__init__.py:4` No new public name, so `__all__` does not change.
- `src/lending/loans.py:52` Loan ids come from `count(1)` and go into `_loans` in checkout order, so the `id` tie-break is stable.

**Safety fact:** After a call to `active_loans`, `Library.loans()` returns the same loans in loan id order, each with `returned` unchanged.
**Proof:** TC-8

## Testing Strategy

### Seams

- **S1**: `Library.active_loans(member_id)`, with loans made by `Library.checkout` and `Library.return_book`. Catches: wrong filter, wrong order, wrong tie-break, an error for an unknown member. Misses: changes to the loan state.
- **S2**: `Library.loans()`, read after a call to `active_loans`. Catches: a call that reorders or changes the loans. Misses: wrong filter or order of `active_loans`.

### Test Cases

All cases use a `Catalog` with `isbn-1` to `isbn-5` and `DAY = date(2026, 3, 1)`. "ids" is `[l.id for l in result]`.

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-1 | S1 | `m1` checks out `isbn-1`, then `isbn-2`, on `DAY`. Call `active_loans("m1")` | ids `[2, 1]`. Each item is a `Loan` with `member_id == "m1"` and `returned is None` | 1.1 |
| TC-2 | S1 | On `DAY`: `m1` checks out `isbn-1`, `m2` checks out `isbn-2`, `m2` checks out `isbn-3`. Call `active_loans("m1")` and `active_loans("m2")` | `m1`: ids `[1]`. `m2`: ids `[3, 2]` | 1.2 |
| TC-3 | S1 | `m1` checks out `isbn-1`, then `isbn-2`, on `DAY`. Return loan 1 on `date(2026, 3, 10)`. Call `active_loans("m1")` | ids `[2]` | 1.3 |
| TC-4 | S1 | `m1` checks out `isbn-1` on `date(2026, 3, 5)`, `isbn-2` on `date(2026, 3, 1)`, `isbn-3` on `date(2026, 3, 3)`. Call `active_loans("m1")` | ids `[2, 3, 1]`. Due dates `[date(2026, 3, 15), date(2026, 3, 17), date(2026, 3, 19)]` | 2.1 |
| TC-5 | S1 | `m1` checks out `isbn-3`, then `isbn-1`, then `isbn-2`, all on `DAY`. Call `active_loans("m1")` | ids `[3, 2, 1]` (not checkout order `[1, 2, 3]` and not isbn order `[2, 3, 1]`) | 2.2 |
| TC-6 | S1 | `m1` checks out `isbn-1` on `DAY` and returns loan 1 on `DAY`. Call `active_loans("m1")` | `[]` | 3.1 |
| TC-7 | S1 | (a) Empty `Library`: call `active_loans("m9")`. (b) `m1` checks out `isbn-1` on `DAY`: call `active_loans("m9")` | (a) `[]`. (b) `[]`. No `LoanError` in (a) or (b) | 3.2 |
| TC-8 | S2 | Setup of TC-4. Call `active_loans("m1")`, then `loans()` | `[l.id for l in loans()]` is `[1, 2, 3]`. Each `returned is None` | none (safety fact) |

## Correctness Properties

### Property 1: The list is in due date order, then in loan id order from highest to lowest

*For any* sequence of checkouts and returns by members `m1` and `m2` on dates from `date(2026, 3, 1)` to `date(2026, 3, 10)`, each pair of adjacent loans `a`, `b` in `active_loans("m1")` has `(a.due, -a.id) < (b.due, -b.id)`.

Test it with `random.Random(7)` and 200 sequences in one `unittest` test. Ignore a checkout that raises `LoanError` (book on loan or loan limit), and continue the sequence. The repository uses the standard library only.

**Validates: Requirements 2.1, 2.2**

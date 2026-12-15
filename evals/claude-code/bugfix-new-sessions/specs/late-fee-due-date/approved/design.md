# Design Document: late-fee-due-date

## Overview
A return on the due date gets a fee of 0.25, because `late_fee` charges `max(days_late, 1)` days. The fix reverts commit 6ced34b: `late_fee` charges `days_late` days again. A return on the due date then costs 0.00, and a return of 1 or more days late still costs 0.25 per day.

## Bug Details
**Condition:** `returned == due`, so `days_late == 0`.

**Trace:**
1. `checkout("m1", "isbn-1", date(2026, 3, 1))` sets `due = date(2026, 3, 15)` (`src/lending/loans.py:52`, `LOAN_DAYS = 14`).
2. `return_book(loan.id, date(2026, 3, 15))` calls `late_fee(date(2026, 3, 15), date(2026, 3, 15))` (`src/lending/loans.py:63`).
3. `days_late = 0` (`src/lending/loans.py:29`). The guard `days_late < 0` is false (`src/lending/loans.py:30`).
4. `DAILY_FEE * max(0, 1)` is `0.25 * 1` = 0.25 (`src/lending/loans.py:32`).
5. `return_book` stores 0.25 in `Loan.fee` and returns it (`src/lending/loans.py:63-64`). `fees_on(library, date(2026, 3, 15))` sums it to 0.25 (`src/lending/report.py:10`).

## Root Cause
`src/lending/loans.py:32`: `return (DAILY_FEE * max(days_late, 1)).quantize(Decimal("0.01"))`.

**Proof:** `git log -S"max(days_late" --oneline` gives only 6ced34b, "Charge a minimum late fee of one day". That commit changed only this line, from `DAILY_FEE * days_late`. It did not change the guard at line 30, which dates from 8ba4542. So `days_late == 0` passes the guard and the minimum makes it 1 day. On 2026-12-14 the desk confirmed that a return on the due date is free (interview.md, bugfix.md 2.1).

## Fix Implementation
Change one line, `src/lending/loans.py:32`, back to its text before 6ced34b:

```python
    return (DAILY_FEE * days_late).quantize(Decimal("0.01"))
```

Do not change the guard at line 30, `DAILY_FEE`, `return_book` or `fees_on`. Add the test cases TC-1, TC-2, TC-3, TC-5, TC-8, TC-9 and TC-10. TC-4, TC-6 and TC-7 exist today.

## Architecture
The change is in one function, `late_fee`, in `src/lending/loans.py`. `Library.return_book` calls it, and `fees_on` reads the result from `Loan.fee`.

## Systems Touched
| System | File | Change |
|---|---|---|
| Fee rule | `src/lending/loans.py:32` | `max(days_late, 1)` becomes `days_late` |
| Return | `src/lending/loans.py:56-64` | None. It stores the result of `late_fee` |
| Report | `src/lending/report.py:8-10` | None. It sums `Loan.fee` |
| Loan tests | `tests/test_loans.py` | New cases TC-1, TC-3, TC-5, TC-9, TC-10 |
| Report tests | `tests/test_report.py` | New cases TC-2, TC-8 |

## Alternatives Considered
### Shape A: revert 6ced34b (selected)
```python
def late_fee(due: date, returned: date) -> Decimal:
    days_late = (returned - due).days
    if days_late < 0:
        return Decimal("0.00")
    return (DAILY_FEE * days_late).quantize(Decimal("0.01"))
```
### Shape B: move the due date into the guard, keep the minimum
```python
def late_fee(due: date, returned: date) -> Decimal:
    days_late = (returned - due).days
    if days_late <= 0:
        return Decimal("0.00")
    return (DAILY_FEE * max(days_late, 1)).quantize(Decimal("0.01"))
```
**Reason:** In Shape B, `days_late` is always 1 or more at the last line, so `max(days_late, 1)` never changes the result. The code then has two rules that give the same minimum, and a reader must find that one of them does nothing. Shape A has one rule. bugfix.md 2.1 selects the revert.

## Components and Interfaces
### `late_fee`
```python
def late_fee(due: date, returned: date) -> Decimal
```
- Precondition: none.
- Result: 0.00 if `returned <= due`. Else 0.25 times the number of days after `due`, with 2 decimal places.
- Errors: none.

### `Library.return_book`
```python
def return_book(self, loan_id: int, today: date) -> Decimal
```
No change. It raises `LoanError` for an unknown or returned loan, else it stores `late_fee(loan.due, today)` in `Loan.fee` and returns it.

## Data Models
No new field. `Loan.fee` (`Decimal`, default 0.00) keeps its one owner, `Library.return_book` (`src/lending/loans.py:63`).

## Error Handling
| Condition | Response |
|---|---|
| Unknown loan ID | `LoanError("unknown loan: <id>")`. No change |
| Loan already returned | `LoanError("loan already returned: <id>")`, `Loan.fee` keeps its value. No change |

## Blast Radius
### Risks
- `src/lending/report.py:10` The end-of-day total goes down by 0.25 for each due-date return. The desk compares this total with the cash drawer (8664579). This is the change that the desk asked for.
- `src/lending/loans.py:32` 6ced34b added the minimum because a fee of 0.00 for a late book confused the staff. After the revert, a late book has `days_late >= 1`, so its fee is 0.25 or more. No late book gets 0.00.
### Cleared
- `src/lending/loans.py:10` `DAILY_FEE` has one reader, line 32. No other code computes a fee.
- `src/lending/loans.py:30` The guard does not change, so early returns still give 0.00.
- `src/lending/loans.py:52` The due date rule does not change.
- `src/lending/__init__.py:4` `late_fee` is not exported. No public interface changes.
- `src/lending/report.py:10` `fees_on` reads `Loan.fee` and recomputes nothing. The repo has no persistence, so no stored fee needs a migration. Past fees stay as they are.

**Safety fact:** For each return 1 or more days late, the fee does not change: `0.25 * days_late` equals `0.25 * max(days_late, 1)` when `days_late >= 1`.
**Proof:** TC-3

## Testing Strategy
### Seams
- **S1**: `Library.return_book` and `Loan.fee`. The tests use this seam today. Catches: a wrong fee for a return date, a fee that is not stored, a changed error. Misses: a wrong sum in the report.
- **S2**: `fees_on(library, day)`. The tests use this seam today. Catches: a wrong end-of-day total, a total that recomputes fees. Misses: nothing that S1 catches by itself.

### Test Cases
All loans come from `checkout("m1", "isbn-1", date(2026, 3, 1))`, so `due == date(2026, 3, 15)`.

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-1 | S1 | `return_book(loan.id, date(2026, 3, 15))` | returns `Decimal("0.00")`, `loan.fee == Decimal("0.00")` | 1.1, 2.1 |
| TC-2 | S2 | return on `date(2026, 3, 15)`, no other return, then `fees_on(library, date(2026, 3, 15))` | `Decimal("0.00")` | 1.2, 2.2 |
| TC-3 | S1 | `return_book(loan.id, date(2026, 3, 16))` | `Decimal("0.25")` | 3.1 |
| TC-4 | S1 | `return_book(loan.id, date(2026, 3, 18))` (exists: `test_late_return_fee`) | `Decimal("0.75")` | 3.2 |
| TC-5 | S1 | `return_book(loan.id, date(2026, 3, 14))` | `Decimal("0.00")` | 3.3 |
| TC-6 | S1 | `return_book(loan.id, date(2026, 3, 10))` (exists: `test_early_return_is_free`) | `Decimal("0.00")` | 3.4 |
| TC-7 | S2 | return on `date(2026, 3, 17)`, no other return, then `fees_on(library, date(2026, 3, 17))` (exists: `test_fees_on_sums_one_day`) | `Decimal("0.50")` | 3.5 |
| TC-8 | S2 | return on `date(2026, 3, 18)`, set `loan.fee = Decimal("9.99")`, then `fees_on(library, date(2026, 3, 18))` | `Decimal("9.99")` | 3.6 |
| TC-9 | S1 | `return_book(loan.id, date(2026, 3, 18))`, then `return_book(loan.id, date(2026, 3, 20))` | second call raises `LoanError`, `loan.fee == Decimal("0.75")` | 3.7 |
| TC-10 | S1 | `return_book(99, date(2026, 3, 15))`, no loan 99 | raises `LoanError` | 3.8 |

## Correctness Properties
### Property 1: no fee on or before the due date
*For any* loan and any return date on or before `due`, `return_book` returns 0.00.
**Validates: Requirements 2.1, 3.3, 3.4**

### Property 2: a fixed daily rate after the due date
*For any* loan and any return date `n` days after `due`, with `n >= 1`, `return_book` returns 0.25 times `n`, so the fee is 0.25 or more.
**Validates: Requirements 3.1, 3.2**

### Property 3: the report total is the sum of stored fees
*For any* library and any day, `fees_on` equals the sum of `Loan.fee` over the loans with `returned == day`.
**Validates: Requirements 2.2, 3.5, 3.6**

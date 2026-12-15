# Design Document: late-fee-due-date

## Overview

`late_fee` charges 0.25 when a book is returned on its due date, because the zero-days case goes to the one-day minimum. The fix changes the free branch in `late_fee` from `days_late < 0` to `days_late <= 0`. Late returns keep the same fee, and `return_book` and `fees_on` follow with no change of their own.

## Bug Details

**Condition:** `returned == due`, so `days_late` is 0.

**Trace** (run at commit 8664579):

1. `Library.checkout("m1", "isbn-1", date(2026, 3, 1))` sets `due = 2026-03-01 + 14 days = 2026-03-15` (`src/lending/loans.py:52`).
2. `Library.return_book(1, date(2026, 3, 15))` calls `late_fee(date(2026, 3, 15), date(2026, 3, 15))` (`src/lending/loans.py:63`).
3. `days_late = (returned - due).days = 0` (`src/lending/loans.py:29`).
4. `0 < 0` is false, so the free branch does not run (`src/lending/loans.py:30-31`).
5. `max(0, 1)` is 1, so the result is `Decimal("0.25")` (`src/lending/loans.py:32`).
6. `return_book` stores 0.25 in `Loan.fee` and returns 0.25 (`src/lending/loans.py:63-64`).

The same run gave `late_fee(date(2026, 3, 15), d)` = 0.00, 0.25, 0.25, 0.50, 0.75 for `d` = 03-14, 03-15, 03-16, 03-17, 03-18. Only 03-15 is wrong.

## Root Cause

`src/lending/loans.py:30`: `if days_late < 0:` puts `days_late == 0` in the charged branch.

**Proof:** Before 6ced34b, line 32 was `DAILY_FEE * days_late`, so the charged branch gave 0.00 for `days_late == 0`. Commit 6ced34b ("Charge a minimum late fee of one day") changed only line 32 to `max(days_late, 1)`. Its reason is "a fee of 0.00 for a late book confused the staff". The commit did not change line 30, so the due date, which is not late, now gets the minimum for late books. `git log -S "max(days_late"` shows only 6ced34b.

## Fix Implementation

Change one line in `src/lending/loans.py:30`:

```python
# before
if days_late < 0:
# after
if days_late <= 0:
```

Keep line 32 as it is. After the fix, line 32 runs only for `days_late >= 1`, and there `max(days_late, 1)` equals `days_late`. No other file changes.

## Architecture

The change is in one function, `late_fee`, in `src/lending/loans.py`. The data flow does not change:

```
Library.return_book --calls--> late_fee --> Loan.fee (stored) --read by--> fees_on
```

## Systems Touched

| System | File | Change |
|---|---|---|
| Fee rule | `src/lending/loans.py:28-32` | `<` becomes `<=` on line 30 |
| Return | `src/lending/loans.py:56-64` | None. It stores and returns the result of `late_fee` |
| Checkout | `src/lending/loans.py:52` | None. It sets `due` |
| Daily report | `src/lending/report.py:8-10` | None. It sums the stored `Loan.fee` |
| Package exports | `src/lending/__init__.py:2` | None. `late_fee` is not exported; tests import it from `lending.loans` |
| Loan tests | `tests/test_loans.py:26-38` | None. Expected values stay the same |
| Report tests | `tests/test_report.py:18-21` | None. Expected value stays 0.50 |

## Alternatives Considered

### Shape A: Fix the free branch in `late_fee` (selected)

```python
def late_fee(due: date, returned: date) -> Decimal:
    days_late = (returned - due).days
    if days_late <= 0:
        return Decimal("0.00")
    return (DAILY_FEE * max(days_late, 1)).quantize(Decimal("0.01"))
```

### Shape B: Special case in `return_book`

```python
def return_book(self, loan_id: int, today: date) -> Decimal:
    ...
    loan.returned = today
    loan.fee = Decimal("0.00") if today == loan.due else late_fee(loan.due, today)
    return loan.fee
```

**Reason:** Shape B gives the fee rule two owners: `late_fee` and `return_book`. `late_fee(due, due)` still gives 0.25, so criterion 2.1 fails. A new caller of `late_fee` must know about the special case. Shape A keeps one owner and one way to compute a fee.

## Components and Interfaces

### `lending.loans.late_fee`

```python
def late_fee(due: date, returned: date) -> Decimal
```

- **Preconditions:** `due` and `returned` are `datetime.date` values.
- **Result:** `Decimal("0.00")` when `returned <= due`. Else `DAILY_FEE * (returned - due).days`, quantized to 0.01.
- **Errors:** None.

### `lending.loans.Library.return_book`

```python
def return_book(self, loan_id: int, today: date) -> Decimal
```

The signature, the errors and the stored data do not change. The result is now 0.00 when `today == loan.due`.

## Data Models

No new field. `Loan.fee: Decimal`, default `Decimal("0.00")` (`src/lending/loans.py:25`), has one writer, `Library.return_book` (`src/lending/loans.py:63`). Fees already stored are not changed.

## Error Handling

| Condition | Response |
|---|---|
| `return_book` with a loan ID that does not exist | Unchanged: `LoanError("unknown loan: <id>")` (`src/lending/loans.py:58-59`) |
| `return_book` for a loan that is already returned | Unchanged: `LoanError("loan already returned: <id>")` (`src/lending/loans.py:60-61`) |
| `late_fee` with `returned == due` | Returns `Decimal("0.00")`. No error |

## Blast Radius

### Risks

- `src/lending/report.py:10` For a day with due-date returns, the `fees_on` total is now 0.25 lower for each such loan than before the fix. The desk compares this total with the cash drawer each evening (8664579). If staff still charge 0.25 at the desk, the drawer and the report do not agree.
- `src/lending/loans.py:25` Loans returned on their due date before the fix keep a stored fee of 0.25. The fix does not correct them (out of scope). There is no persistence in this repo, so this matters only if the data is stored elsewhere.

### Cleared

- `src/lending/loans.py:63` This is the only caller of `late_fee` (search for `late_fee` in `src` and `tests`). No other code computes a fee.
- `src/lending/loans.py:32` For `days_late >= 1`, `max(days_late, 1)` equals `days_late`, so the result for each late return is the same as before the fix.
- `src/lending/loans.py:52` `checkout` does not read the fee. The due date stays `today + LOAN_DAYS`.
- `tests/test_loans.py:34-38` `test_double_return` returns on 2026-03-01, before the due date. The fee is 0.00 before and after the fix.
- `tests/test_loans.py:26-32`, `tests/test_report.py:18-21` These tests return 3 days late, 5 days early and 2 days late. The fix does not change those branches.

**Safety fact:** A book returned 1 day after its due date still gives a fee of 0.25 from `return_book`, so the one-day minimum for late books stays.
**Proof:** TC-3

## Testing Strategy

### Seams

- **S1**: `lending.Library` (`checkout`, `return_book`, `Loan.fee`, `LoanError`). The tests use it today. Catches: a wrong fee returned or stored, a wrong due date, a changed error message. Misses: a defect in `late_fee` that a caller other than `return_book` would see.
- **S2**: `lending.loans.late_fee(due, returned)`. Catches: a wrong fee for a given number of days late, with no `Library`. Misses: a fee that `return_book` does not store.
- **S3**: `lending.report.fees_on(library, day)`. The tests use it today. Catches: a report total that does not match the stored fees. Misses: a wrong fee that is also stored wrong.

### Test Cases

All S1 and S3 cases start from a new `Library` with books `isbn-1` and `isbn-2`. The first loan has ID 1.

| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-1 | S2 | `late_fee(date(2026, 3, 15), date(2026, 3, 15))` | `Decimal("0.00")`. Before the fix: `Decimal("0.25")` | 1.1, 2.1 |
| TC-2 | S1 | `checkout("m1", "isbn-1", date(2026, 3, 1))`, then `return_book(1, date(2026, 3, 15))` | Returns `Decimal("0.00")`; `loan.fee == Decimal("0.00")`. Before the fix: 0.25 for both | 1.2, 2.2 |
| TC-3 | S1 | `checkout("m1", "isbn-1", date(2026, 3, 1))`, then `return_book(1, date(2026, 3, 16))` | Returns `Decimal("0.25")`; `loan.fee == Decimal("0.25")` | 3.1 |
| TC-4 | S1 | `checkout("m1", "isbn-1", date(2026, 3, 1))`, then `return_book(1, date(2026, 3, 17))` | Returns `Decimal("0.50")` | 3.2 |
| TC-5 | S1 | `checkout("m1", "isbn-1", date(2026, 3, 1))`, then `return_book(1, date(2026, 3, 18))` | Returns `Decimal("0.75")` | 3.3 |
| TC-6 | S1 | `checkout("m1", "isbn-1", date(2026, 3, 1))`, then `return_book(1, date(2026, 3, 14))` | Returns `Decimal("0.00")` | 3.4 |
| TC-7 | S2 | `late_fee(date(2026, 3, 15), date(2026, 3, 16))` | `Decimal("0.25")` | 3.1 |
| TC-8 | S2 | `late_fee(date(2026, 3, 15), date(2026, 3, 17))` | `Decimal("0.50")` | 3.2 |
| TC-9 | S2 | `late_fee(date(2026, 3, 15), date(2026, 3, 18))` | `Decimal("0.75")` | 3.3 |
| TC-10 | S2 | `late_fee(date(2026, 3, 15), date(2026, 3, 14))` | `Decimal("0.00")` | 3.4 |
| TC-11 | S3 | `checkout("m1", "isbn-1", date(2026, 3, 1))` (due 03-15) and `checkout("m2", "isbn-2", date(2026, 2, 28))` (due 03-14); return both on `date(2026, 3, 15)`; then `fees_on(library, date(2026, 3, 15))` | `Decimal("0.25")` (0.00 + 0.25) | 3.5, 2.2 |
| TC-12 | S1 | `checkout("m1", "isbn-1", date(2026, 3, 1))`, `return_book(1, date(2026, 3, 1))`, then `return_book(1, date(2026, 3, 1))` again | Raises `LoanError` with message `"loan already returned: 1"` | 3.6 |
| TC-13 | S1 | `return_book(99, date(2026, 3, 15))` with no loans | Raises `LoanError` with message `"unknown loan: 99"` | 3.7 |
| TC-14 | S1 | `checkout("m1", "isbn-1", date(2026, 3, 1))` | `loan.due == date(2026, 3, 15)` | 3.8 |

## Correctness Properties

`hypothesis` is not installed. Check each property with a loop over the stated range in `unittest`.

### Property 1: No fee on or before the due date

*For any* `due` and any `returned` with `returned <= due` (`returned` from `due - 30 days` to `due`), `late_fee(due, returned)` is `Decimal("0.00")`.

**Validates: Requirements 2.1, 3.4**

### Property 2: Late fee is 0.25 for each day late

*For any* `due` and any `n` from 1 to 30, `late_fee(due, due + timedelta(days=n))` is `Decimal("0.25") * n` with 2 decimal places, so it is never less than 0.25.

**Validates: Requirements 3.1, 3.2, 3.3**

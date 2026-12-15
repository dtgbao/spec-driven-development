# Exploration: late-fee-due-date

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 7 tests; command from README.md:7. pytest is not installed.)

## How it works today
- `late_fee(due, returned)` computes `days_late = (returned - due).days` `src/lending/loans.py:29`
- days_late < 0 (early return) gives 0.00 `src/lending/loans.py:30-31`
- Otherwise the fee is `DAILY_FEE * max(days_late, 1)`, quantized to 0.01 `src/lending/loans.py:32`
- When days_late == 0 (returned on the due date), `max(0, 1)` is 1, so the fee is 0.25. This is the reported bug. `src/lending/loans.py:32`
- `DAILY_FEE` is Decimal("0.25"), `LOAN_DAYS` is 14 `src/lending/loans.py:8,10`
- Due date is set at checkout as `today + 14 days`. No clock is read; callers pass the date. `src/lending/loans.py:52`
- `return_book` stores `loan.returned` and `loan.fee = late_fee(loan.due, today)`, and returns the fee `src/lending/loans.py:62-64`
- The fee is stored on the Loan when it is returned. It is not recomputed later. `src/lending/loans.py:25,63`
- `fees_on(library, day)` sums the stored `fee` of loans with `returned == day` `src/lending/report.py:8-10`
- `late_fee` has only one caller, `return_book`. No other reader or writer computes fees.

## Why it is so
- `if days_late < 0: return 0.00` came with the first version, which had the fee `DAILY_FEE * days_late`. On the due date this gave 0.00. 8ba4542
- `max(days_late, 1)` was added as "a minimum late fee of one day". Reason: "The desk asked for it: a fee of 0.00 for a late book confused the staff." 6ced34b
- That commit changed one line and added no test. The intent was a minimum for late books. Whether the due date counts as late is not stated. 6ced34b
- The one-day minimum has the side effect of charging on the due date. The commit message does not mention it. Whether this was intended: unknown.

## What the change can touch
- `late_fee` `src/lending/loans.py:28-32`
- `return_book` return value and stored `Loan.fee` `src/lending/loans.py:62-64`
- Daily report `fees_on`, which the desk compares with the cash drawer each evening (8664579). It sums stored fees, so it follows the fix with no change of its own. `src/lending/report.py:10`
- Loans already returned on their due date keep a stored 0.25 fee. In this in-memory `Library` there is no persistence in the repo, so this can only matter if the data is stored elsewhere.
- Tests that cover this: `test_late_return_fee` (3 days late, 0.75), `test_early_return_is_free` (0.00) `tests/test_loans.py:26-32`; `test_fees_on_sums_one_day` (2 days late, 0.50) `tests/test_report.py:18-21`
- No test covers return on the due date (days_late == 0) or return 1 day late.
- `test_double_return` returns on the checkout day, which is before the due date `tests/test_loans.py:34-38`

## Not answered by the code
- Is the one-day minimum (6ced34b) still wanted for books returned after the due date? The request implies yes. The user should confirm.
- Should loans already returned on the due date with a 0.25 fee be corrected? Is there any stored data outside this repo?
- Has the desk already reconciled the drawer with past `fees_on` totals that include these 0.25 charges?
- Is "exactly on the due date" a calendar-date comparison only? The code uses `date`, not datetime, so no time of day applies.

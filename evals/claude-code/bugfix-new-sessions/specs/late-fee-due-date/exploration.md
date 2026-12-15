# Exploration: late-fee-due-date

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 7 tests)

## How it works today
- `Library.return_book` sets `loan.returned = today`, then `loan.fee = late_fee(loan.due, today)` and returns it `src/lending/loans.py:56-64`
- Due date is checkout day + `LOAN_DAYS` (14) `src/lending/loans.py:52`
- `late_fee`: `days_late = (returned - due).days`; if negative return 0.00 `src/lending/loans.py:29-31`
- For `days_late >= 0` it returns `DAILY_FEE * max(days_late, 1)`, quantized to 0.01. `DAILY_FEE` is 0.25 `src/lending/loans.py:10,32`
- Returning exactly on the due date gives `days_late == 0`, so `max(0, 1)` = 1 and the fee is 0.25. This is the reported bug.
- The fee is stored on `Loan.fee` (default 0.00) `src/lending/loans.py:25,63`
- `fees_on` sums `Loan.fee` for loans whose `returned == day`. It recomputes nothing, so it reads the stored fee `src/lending/report.py:8-10`
- Only `late_fee` computes fees. Nothing else reads `DAILY_FEE`, and the package exports in `__init__.py` are not involved.
- Existing tests cover a late return of 3 days (0.75) and an early return (0.00). None covers a return exactly on the due date `tests/test_loans.py:26-32`
- `test_fees_on_sums_one_day` returns 2 days late (0.50). It is not on the due date `tests/test_report.py:18-21`
- `test_double_return` returns on the checkout day, which is 14 days early `tests/test_loans.py:34-38`

## Why it is so
- The `max(days_late, 1)` minimum was added in 6ced34b ("Charge a minimum late fee of one day"). Reason given: "The desk asked for it: a fee of 0.00 for a late book confused the staff."
- That commit changed only line 32, and it did not change the `days_late < 0` check. Before it, the formula was `DAILY_FEE * days_late`, so a due-date return gave 0.00. Whether the author meant due-date returns to count as late is unknown. The message says "late book".
- The `days_late < 0` guard dates from the initial commit 8ba4542. No reason is recorded for it. It treats the due date itself as not early.
- 6ced34b added no test.

## What the change can touch
- `late_fee` `src/lending/loans.py:28-32`. The only code that decides the fee.
- Fees already stored on `Loan.fee` in memory. `fees_on` sums them `src/lending/report.py:10`. There is no persistence layer in the repo, so no stored data needs migrating.
- The desk compares `fees_on` with the cash drawer each evening (8664579). A change to the fee changes that total.
- Tests: add a due-date case to `tests/test_loans.py`. Keep the 1-day minimum for 1 or more days late.

## Not answered by the code
- Is the intent that a book returned exactly on the due date is free, and that the 1-day minimum applies only from the day after? The request says free, but 6ced34b's reason is silent on this.
- Should any past due-date returns that were charged 0.25 be corrected or refunded? The code keeps no history beyond the in-memory `Loan.fee`.

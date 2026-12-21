# Exploration: loan-renewal

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 7 tests)
**Standards:** none (no coding-standards skill found; pytest is not installed)

## How it works today
- Request #42: add a renew action giving the member 14 more days. Renewals are unlimited, and are allowed when the book is already late. `.specs/loan-renewal/.flow/request.md:1`
- Constants: `LOAN_DAYS = 14`, `MAX_LOANS = 3`, `DAILY_FEE = 0.25`. `src/lending/loans.py:8-10`
- `Loan` is a mutable dataclass with fields id, member_id, isbn, start, due, returned, fee. `loans.py:17-25`
- There is no renewal count or renewal history on `Loan`. `loans.py:17-25`
- `Library` keeps loans in the dict `_loans`, keyed by id. The caller passes `today`, and no code reads a clock. `loans.py:35-39`
- `checkout` sets `due = today + 14 days`. It rejects an unknown ISBN, a book already on loan, and a member with 3 or more active loans. `loans.py:44-54`
- `return_book` raises `LoanError` for an unknown loan or one already returned. It sets `returned` and computes `fee` once, at return time. `loans.py:56-64`
- `late_fee(due, returned)` returns 0.00 if returned on or before due. Otherwise it returns 0.25 times max(days_late, 1). `loans.py:28-32`
- The fee reads `loan.due` only at return time. A renewal that moves `due` changes the fee. Nothing stores a fee for a loan that is still open. `loans.py:63`
- `Library` has no lookup of one loan by id apart from the private `_loans`. The public `loans()` returns a list copy. `loans.py:41-42`
- `report.fees_on(library, day)` sums `fee` of loans with `returned == day`. `on_loan` counts loans with `returned is None`. Neither reads `due`. `src/lending/report.py:8-14`
- Public exports are `Book, Catalog, Library, Loan, LoanError`. `src/lending/__init__.py:1-4`
- Errors are `LoanError` with a message of the form "<reason>: <id>". `loans.py:46-61`
- Tests are `unittest`, 7 tests: 5 in `tests/test_loans.py` (checkout due date, loan limit, late fee, early return free, double return) and 2 in `tests/test_report.py`. No test covers `due` after any change.
- README gives the test command, and says "Python standard library only". `README.md:3-7`

## Why it is so
- The caller passes the date so that tests need no clock. 8ba4542
- The limit of 3 active loans exists because two members took all the popular titles in the first week. d0c3936
- The minimum late fee of one day exists because the desk found a fee of 0.00 for a late book confusing. 6ced34b
- `fees_on` exists because the desk compares it with the cash drawer each evening. 8664579
- Today staff return and re-checkout to extend, which is the workaround the request names. Why no renew existed: unknown.
- One branch, one copy per book. 8ba4542

## What the change can touch
- `Library` needs a new method, for example `renew(loan_id, today)`, beside `checkout` and `return_book`. `loans.py:44-64`
- `Loan.due` is the only field that a renewal needs to change. `loans.py:23`
- `late_fee` and `return_book` follow the new `due` with no change. `loans.py:28-32,63`
- `report.fees_on` and `on_loan` are unaffected, because they read `fee` and `returned`. `report.py:8-14`
- The MAX_LOANS check and the book-on-loan check run only in `checkout`. A renewal that keeps the same loan does not trip either. `loans.py:47-51`
- Tests would be added to `tests/test_loans.py`.
- `__init__.py` needs no change unless a new public name is added.

## Not answered by the code
- Is the 14 days counted from the current due date, or from the renewal day? The two differ when the book is already late or renewed early.
- Does a renewal of a late book forgive or charge the late fee for the days already late? Today the fee exists only at return. After renewal from the old due date, the loan could still be late.
- Is renewing a returned loan an error, as with `return_book` ("loan already returned")? An unknown loan?
- Does the member need to be checked, so that only the borrower can renew? The phone request is made at the desk by staff.
- Is a record of renewals needed (a count or history), though there is no limit?
- What should the desk see in the end-of-day report, if anything, for renewals?
- Could another member's hold or reservation ever block a renewal? None exists today.

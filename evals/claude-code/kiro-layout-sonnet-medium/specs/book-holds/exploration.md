# Exploration: book-holds

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 7 tests). pytest is not installed.

## How it works today
- Request: members place a hold on a book that is on loan; requirements-first. `.specs/book-holds/request.md:1`
- No hold, reservation or queue concept exists anywhere in the code. `src/lending/`
- `Library` keeps loans in memory in `_loans: dict[int, Loan]`. Ids come from `count(1)`. There is no persistence. `src/lending/loans.py:38`
- `checkout(member_id, isbn, today)` checks in this order: unknown ISBN, book already on loan, member at loan limit. Each raises `LoanError`. `loans.py:45-51`
- "On loan" means a loan with that ISBN and `returned is None`. `loans.py:47`
- There is one copy per ISBN. The catalog is keyed by ISBN, and `add` overwrites. `catalog.py:18`
- `MAX_LOANS = 3` counts a member's active loans. `LOAN_DAYS = 14`. `DAILY_FEE = 0.25`. `loans.py:8-10`
- `return_book(loan_id, today)` sets `returned` and `fee`, and returns the fee. It does nothing else, so no hook runs when a book comes back. `loans.py:56-64`
- `late_fee` charges a minimum of 1 day when late (`max(days_late, 1)`) and 0.00 when early. `loans.py:28-32`
- Members are plain strings (`member_id`). No member class and no validation. `loans.py:19`
- Callers pass `today`; the code never reads the clock. `loans.py:44`
- `report.fees_on(library, day)` sums `fee` of loans returned on `day`. `report.on_loan(library)` counts loans with `returned is None`. Both read `library.loans()`. `report.py:8-14`
- `lending/__init__.py` exports `Book, Catalog, Library, Loan, LoanError` through `__all__`. `__init__.py:4`
- Tests use `unittest`, with a `DAY` constant and a `setUp` that builds a catalog and a `Library`. `tests/test_loans.py`, `tests/test_report.py`
- No test covers the "book is on loan" error, the unknown ISBN error, or the unknown loan error.

## Why it is so
- One branch, one copy per book, and callers pass the date so tests need no clock: 8ba4542
- Loan limit of 3: two members took all the popular titles in week one: d0c3936
- Minimum late fee of one day: the desk found a 0.00 fee for a late book confusing: 6ced34b
- `fees_on` exists so the desk can compare it with the cash drawer each evening: 8664579
- Why holds were not built in the first commits: unknown

## What the change can touch
- `Library.checkout`: a hold on a book could change the "book is on loan" and loan-limit rules. `loans.py:44-54`
- `Library.return_book`: the only place a book becomes available. `loans.py:56-64`
- New state on `Library`, or a new class beside it, plus an export in `__init__.py:1-4`
- `report.py`: `on_loan` and `fees_on` read loans only. If the desk wants hold figures, it needs a new function.
- `Loan` dataclass fields. `loans.py:17-25`
- `README.md:3` describes the lending rules. It would need a hold line.
- Tests in `tests/` (7 today); there is no hold test file.

## Not answered by the code
- Can one member hold a book they already have on loan? Can they hold one that is not on loan?
- How many holds can one member have, and how many holds can one book have?
- Does the hold queue go first-come, first-served?
- When a held book is returned, is it reserved for the first holder? If so, for how many days, and who is told?
- Do holds count against `MAX_LOANS`? Can the holder at the front of the queue check out when they are at the limit?
- Can a member cancel a hold? Do holds expire?
- Do holds cost a fee?
- Should holds be reported in the end-of-day report?
- Must holds survive a restart? Today there is no persistence at all.

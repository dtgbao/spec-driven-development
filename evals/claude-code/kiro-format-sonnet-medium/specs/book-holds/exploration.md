# Exploration: book-holds

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 7 tests)

## How it works today
- No hold, reservation or queue concept exists anywhere in the code (`src/lending/`).
- `Library` keeps loans in `_loans: dict[int, Loan]` with ids from `count(1)`; state is in memory only `src/lending/loans.py:38-39`
- `Loan` fields: id, member_id, isbn, start, due, returned, fee `src/lending/loans.py:17-25`
- `checkout` checks in order: unknown ISBN, book already on loan, member at limit `src/lending/loans.py:44-51`
- "On loan" means a loan for that ISBN with `returned is None` `src/lending/loans.py:47`
- A checkout on a loaned book raises `LoanError("book is on loan: ...")`. This is the point where a hold would attach `src/lending/loans.py:48`
- Limit is 3 active loans per member (`MAX_LOANS`), loan period 14 days, fee 0.25 per day `src/lending/loans.py:8-10`
- `return_book` sets `returned` and `fee`, and returns the fee. It does nothing else, so nothing runs when a book comes back `src/lending/loans.py:56-64`
- `late_fee`: 0 if early or on time, else 0.25 x max(days_late, 1) `src/lending/loans.py:28-32`
- The catalog has one `Book` per ISBN, so there is one copy per title `src/lending/catalog.py:11-24`
- Members are plain strings. There is no member registry, so no member validation `src/lending/loans.py:44`
- Callers pass `today`. No code reads a clock `README.md:3`
- Errors are `LoanError` with a message string. There are no error subclasses `src/lending/loans.py:13`
- `report.py` has `fees_on(library, day)` and `on_loan(library)`. Both read `library.loans()` `src/lending/report.py:8-14`
- `__init__.py` exports Book, Catalog, Library, Loan, LoanError `src/lending/__init__.py:4`

## Why it is so
- One copy per book, and callers pass the date so tests need no clock: 8ba4542
- 3-loan limit: two members took all the popular titles in week one: d0c3936
- Minimum late fee of one day: a 0.00 fee on a late book confused staff: 6ced34b
- `fees_on` exists because the desk compares it with the cash drawer each evening: 8664579
- Why checkout rejects a loaned book instead of queueing: unknown (the code and commit messages say nothing)
- Why there is no member registry: unknown

## What the change can touch
- `Library.checkout`, the "book is on loan" and limit checks `src/lending/loans.py:44-54`
- `Library.return_book`, the only place a book becomes available `src/lending/loans.py:56-64`
- `Library` state and `loans()` accessor, for a new hold store `src/lending/loans.py:35-42`
- Public exports `src/lending/__init__.py:4`
- Reports. `on_loan` and `fees_on` read loans only, so holds would not change them unless the desk asks `src/lending/report.py`
- Tests. Add to `tests/test_loans.py` (uses `setUp` with 5 books) and possibly `tests/test_report.py`
- README, which documents only the test command

## Not answered by the code
- Who can hold: any member, or only one who does not already have the book out? Can a member hold a book that is on the shelf?
- Is there a limit on holds per member? Do holds count toward the 3-loan limit?
- Order of the queue: first come, first served? Can a member hold the same book twice?
- On return, is the book reserved for the first holder? For how long, and what happens if they do not collect it?
- Does the next checkout by anyone else get refused while a hold is waiting?
- Can a hold be cancelled? Does it expire?
- How is a member told that the book is ready? There is no notification mechanism.
- Should the end-of-day report show holds?
- Do holds persist? Today all state is in memory.

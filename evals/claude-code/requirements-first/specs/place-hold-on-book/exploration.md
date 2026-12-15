# Exploration: place-hold-on-book

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 7 tests, OK). Without `PYTHONPATH=src` the import of `lending` fails. The command is from `README.md:7`.

## How it works today
- No hold, reservation or waitlist concept exists. `grep` finds no such code in `src/` or `tests/`.
- The library has one branch and one copy of each book. Books are keyed by ISBN in `Catalog._books`. `src/lending/catalog.py:11-24`
- `Book` is a frozen dataclass with `isbn`, `title` and `author`. It has no copy count or status field. `catalog.py:4-8`
- "On loan" is not stored on the book. It is derived: a `Loan` with the same isbn and `returned is None`. `src/lending/loans.py:47`
- `Library.checkout(member_id, isbn, today)` checks in this order: unknown isbn, book already on loan, member at limit. Each failure raises `LoanError` with a string message. `loans.py:44-54`
- `MAX_LOANS = 3` counts a member's active loans. `LOAN_DAYS = 14` and `DAILY_FEE = 0.25`. `loans.py:8-10,49-51`
- `return_book(loan_id, today)` sets `returned` and `fee`. It raises `LoanError` for an unknown loan or a loan that is already returned. It does not look at anyone waiting. `loans.py:56-64`
- `late_fee` returns 0.00 for an early return. A late return costs `0.25 * max(days_late, 1)`, so a return on the due day costs 0.25. `loans.py:28-32`
- All state is in memory: `Library._loans` (dict by id) and `_ids` (counter). There is no persistence. `loans.py:38-39`
- Callers pass `today` to every dated call. There is no clock in the code. `README.md:3`
- Member is a bare string `member_id`. There is no Member class and no member validation. `loans.py:20,44`
- Report readers of loan state: `fees_on` sums fees of loans returned on a day. `on_loan` counts loans with `returned is None`. `src/lending/report.py:8-14`
- Public exports are `Book, Catalog, Library, Loan, LoanError`. `src/lending/__init__.py:4`

## Why it is so
- One branch, one copy of each book, and the caller passes the date so tests need no clock. 8ba4542
- Loan limit of 3: two members took all the popular titles in the first week. d0c3936. This is the only stated demand pressure on popular books.
- Minimum late fee of one day: a fee of 0.00 for a late book confused the staff. 6ced34b
- `fees_on` exists because the desk compares it with the cash drawer each evening. 8664579
- Why `LoanError` is used for every rule failure, and why on-loan status is derived and not stored: unknown.
- Why there is no member model: unknown.

## What the change can touch
- `Library.checkout` rejects a book that is on loan. A hold may change this check, for example when a held book is returned. `loans.py:47-48`
- `Library.return_book` is the point where a held book becomes available. `loans.py:56-64`
- `MAX_LOANS` check. A hold may or may not count toward the limit, and a hold-fulfilled checkout still goes through it. `loans.py:49-51`
- `Library` has no place to store holds. A new store would sit next to `_loans`. `loans.py:38`
- `report.py` counts only loans. A hold count or report would be new code. `report.py:8-14`
- `Library.loans()` returns all `Loan` objects, including returned ones. `loans.py:41-42`
- `src/lending/__init__.py` exports, if a `Hold` type is added.
- Tests: `tests/test_loans.py` (5 tests, `unittest`, setUp with 5 books) and `tests/test_report.py` (2 tests). Neither has hold coverage.
- `README.md` has 7 lines and no rules section.

## Not answered by the code
- May a member hold a book that is available? Or only a book that is on loan, as the request says?
- May a member hold a book they already have on loan? May a member place two holds on the same book?
- How are holds ordered when several members hold the same book? Is it first come, first served?
- When a held book is returned, is it reserved for the first holder? For how long, and what happens when the holder does not collect it?
- Does a hold count toward the 3-loan limit? Does a member at the limit still get to hold?
- Can a member cancel a hold? Is there a cap on holds per member?
- Is a hold on an unknown ISBN an error, as in `checkout`?
- Should the desk report show holds?
- Do holds need to persist, given that all state is in memory today?

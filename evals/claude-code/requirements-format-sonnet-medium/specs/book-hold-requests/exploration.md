# Exploration: book-hold-requests

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 7 tests; pytest is not installed)

## How it works today
- No hold, reservation or waitlist concept exists anywhere in the code (grep of src and tests).
- `Library.checkout(member_id, isbn, today)` is the only way to start a loan `src/lending/loans.py:44`
- Checkout rejects an unknown ISBN with `LoanError` `loans.py:45`
- Checkout rejects a book with an unreturned loan: "book is on loan" `loans.py:47`
- Checkout rejects a member with 3 or more active loans `loans.py:49-51`, `MAX_LOANS = 3` `loans.py:9`
- "On loan" is derived: a loan with `returned is None`. No status field on `Book` `catalog.py:5-8`
- `return_book(loan_id, today)` sets `returned` and `fee`, and returns the fee `loans.py:56-64`. Nothing runs after a return, and nobody is notified.
- Loan period is 14 days `loans.py:8`. Late fee is 0.25 per day, with a 1-day minimum when late `loans.py:28-32`
- State is in-memory only: `Library._loans` dict and an id counter `loans.py:38-39`. There is no persistence.
- Callers pass `today`, and there is no clock `loans.py:44`. All errors are `LoanError` with a text message.
- `Library` holds the `Catalog`. Members are plain `str` ids with no member record or validation.
- `report.fees_on(library, day)` sums fees of loans returned that day `report.py:8-10`. `on_loan` counts unreturned loans `report.py:13-14`. Both read `library.loans()`.
- Public API is exported from `src/lending/__init__.py:1-4`.

## Why it is so
- One branch, one copy per book, and callers pass the date so tests need no clock: 8ba4542
- 3-loan cap: two members took all the popular titles in the first week: d0c3936
- 1-day minimum late fee: a 0.00 fee on a late book confused the staff: 6ced34b
- `fees_on` exists because the desk compares it with the cash drawer each evening: 8664579
- No reason is recorded for holds being absent, or for the 14-day period, the 0.25 rate or the exact cap value: unknown

## What the change can touch
- `Library.checkout` rules (on-loan check, the cap) `loans.py:47-51`: a held book may need a different rule for non-holders
- `Library.return_book` `loans.py:56-64`: the point where a hold could become ready
- `Library` state (a new hold store next to `_loans`) `loans.py:38`
- `LoanError` and the error messages. Tests assert on `LoanError` `tests/test_loans.py:23,37`
- `report.py`: a possible new figure, such as holds waiting. `fees_on` and `on_loan` must not change.
- Public exports `__init__.py:4`
- Tests `tests/test_loans.py` and `tests/test_report.py`, and the README

## Not answered by the code
- Can a member hold a book that is available now (not on loan), or only one that is on loan?
- Can the member who has the book on loan hold it? Can a member place two holds on one book?
- Is there a cap on holds per member? Do holds count toward `MAX_LOANS`?
- Is the queue first-come first-served? Does one hold block other members from checkout once the book is returned?
- Does a hold expire? Is there a pickup window after the return? How does the member learn that the book is ready (there is no notification mechanism)?
- Can a member cancel a hold? Can staff cancel one?
- Does a hold on an unknown ISBN raise `LoanError`?
- Does the hold-holder at the head of the queue bypass or still face the 3-loan cap at checkout?
- Are there fees for holds, or a report figure for them?
- Must holds persist? Today nothing does.

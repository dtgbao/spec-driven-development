# Exploration: loan-history-csv-export

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (from `README.md:7`; NOT RUN: Bash was denied mid-task. 7 tests found by reading: 5 in test_loans.py, 2 in test_report.py)

## How it works today
- "Loan history" is `Library.loans()`, which returns all loans (active and returned) in insertion order, as a new list `src/lending/loans.py:41`
- `Loan` is a mutable dataclass: id, member_id, isbn, start, due, returned (date or None), fee (Decimal, default 0.00) `src/lending/loans.py:17-25`
- Loans are stored in `Library._loans` (dict by id). Ids come from `count(1)`. Nothing is persisted `src/lending/loans.py:38-39`
- `return_book` is the only writer of `returned` and `fee`. `checkout` is the only creator of loans `src/lending/loans.py:44-64`
- Fee is a Decimal with 2 places. It is 0.00 for an early or on-time return, and at least 0.25 for a late return `src/lending/loans.py:28-32`
- An active loan has `returned=None` and `fee=0.00`. The fee for an unreturned loan is not computed `src/lending/loans.py:25`
- Loan has only `isbn`, not title or author. Titles come from `Catalog.find(isbn)`, which returns None for an unknown isbn `src/lending/catalog.py:20`
- The only existing reader of loans is `report.py`: `fees_on` and `on_loan`. Both take a `Library` and return a value, with no I/O `src/lending/report.py:8-14`
- Callers pass the date. No code reads the clock `README.md:3`
- The stdlib is the only dependency. `README.md:3`
- Public API is re-exported in `src/lending/__init__.py:1-4`. `report` is not re-exported, and tests import it as `lending.report`
- No `src/lending/export.py` exists. No code writes files or uses `csv`
- Tests use unittest with a `setUp` that builds a Catalog and a Library, and fixed dates such as `DAY = date(2026, 3, 1)` `tests/test_report.py:8-16`

## Why it is so
- Callers pass the date so tests need no clock: 8ba4542
- Minimum late fee of one day: 6ced34b. The desk asked for it because a 0.00 fee for a late book confused the staff
- Limit of 3 active loans: d0c3936. Two members took all the popular titles
- `report.py` exists so the desk can compare `fees_on` with the cash drawer each evening: 8664579
- Why Decimal is used for fees: unknown (no commit message says)
- Why `loans()` returns a copy of the list: unknown

## What the change can touch
- `src/lending/export.py` (new). It follows the pattern of `report.py`, which is a separate module that is not in `__all__`
- `src/lending/__init__.py:4` if the function should be exported publicly
- New `tests/test_export.py`, following the `tests/test_report.py` pattern
- `README.md`, only if the export is documented
- `Loan` fields in `src/lending/loans.py:17-25`. Adding a field changes the CSV columns
- `loans_to_csv(loans)` takes a list, so `Library.loans()` can feed it with no change to `Library`

## Not answered by the code
- Which columns, in which order? Include title and author (needs a Catalog lookup, but the signature takes only `loans`)? Include the member id?
- How should a loan that is not returned appear: an empty `returned` cell, and a fee of 0.00 or empty?
- Date format (ISO 8601 assumed?) and fee format (always 2 decimals?)
- Header row? Line ending (`\r\n` from the csv module, or `\n`)?
- Is the export all loans, or can it be filtered (member, date range)?
- Who calls it and where does the output go (CLI, file, none yet)? The request says no file writing
- Does member id or other personal data need special handling in an export?
- Is a spreadsheet formula-injection guard wanted for text cells (member_id, title)?

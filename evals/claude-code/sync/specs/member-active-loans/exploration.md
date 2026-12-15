# Exploration: member-active-loans

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 7 tests; from README.md:7)

## How it works today
- Request: list the active loans of one member, sorted by due date. `.specs/member-active-loans/request.md:1`
- `Library` keeps loans in `_loans: dict[int, Loan]`, keyed by loan id, in insertion order. `src/lending/loans.py:38`
- `Library.loans()` returns all loans (active and returned) as a list. It has no filter or sort. `src/lending/loans.py:41`
- Active means `returned is None`. This rule is repeated inline in three places. `src/lending/loans.py:47`, `src/lending/loans.py:49`, `src/lending/report.py:14`
- `checkout` already builds a per-member active list: `member_id == member_id and returned is None`. It is a local variable, not a public method, and is used only for the `MAX_LOANS` check. `src/lending/loans.py:49-51`
- `Loan` is a mutable dataclass with `id, member_id, isbn, start, due, returned, fee`. `due` is a `date`. `src/lending/loans.py:17-25`
- `due` is `start + LOAN_DAYS (14)`. All loans have the same term, so due order equals checkout order, and ties happen for loans checked out on the same day. `src/lending/loans.py:8,52`
- No sort is applied to loans anywhere. `Catalog.all()` sorts by isbn, and that is the only sort in the code. `src/lending/catalog.py:23-24`
- Callers pass the date. Nothing reads a clock. `README.md:3`, `src/lending/loans.py:44`
- Public API is exported in `__init__.__all__`: Book, Catalog, Library, Loan, LoanError. `src/lending/__init__.py:4`
- `report.py` holds free functions that take a `Library` (`fees_on`, `on_loan`). `Library` holds the methods for loan state. `src/lending/report.py:8,13`
- Unknown members are not validated. A member is only a `member_id` string on a loan. There is no member class or registry. `src/lending/loans.py:20`
- Tests use `unittest` with `Library(catalog)` fixtures and a fixed `DAY`. `tests/test_loans.py:10-15`, `tests/test_report.py:11-16`
- Tests that touch active loans: `test_loan_limit` (`tests/test_loans.py:20`) and `test_on_loan_counts_active_loans` (`tests/test_report.py:23`). No test covers listing or ordering.

## Why it is so
- Callers pass the date so tests need no clock. 8ba4542
- One branch, one copy of each book. This explains the "book is on loan" check. 8ba4542
- The 3-loan limit exists because two members took all the popular titles in the first week. It created the per-member active list. d0c3936
- Minimum late fee of one day, because the desk found a 0.00 fee for a late book confusing. 6ced34b
- `report.py` was added for the desk's evening comparison of `fees_on` with the cash drawer. 8664579
- Why `loans()` has no filter and why "active" is repeated inline: unknown. No commit message says.

## What the change can touch
- `Library` is the natural home, next to `loans()` and `checkout`. `src/lending/loans.py:41-54`
- The inline active check in `checkout` could reuse a new method. That would change working code. `src/lending/loans.py:49`
- `report.on_loan` counts active loans and could share the "active" definition. `src/lending/report.py:13-14`
- `__init__.py` exports only if a new public name is added. `src/lending/__init__.py`
- Tests: add to `tests/test_loans.py`. `LoanTests.setUp` has 5 books. `tests/test_loans.py:11-15`
- `README.md` documents only how to run tests. Nothing to update there unless the user wants it.

## Not answered by the code
- Return type: `list[Loan]` or something else, such as a summary with the book title?
- Tie-break for equal due dates: loan id, isbn, or insertion order?
- Unknown or empty member: return an empty list, or raise `LoanError`?
- Should the result be a copy of the `Loan` objects or the live mutable ones that `loans()` returns?
- Should `checkout` and `report.on_loan` be refactored to share the new "active" rule, or stay unchanged?
- Is this an in-library API only? The repo has no CLI or HTTP layer.
- Should overdue loans be marked or flagged, given that the sort is by due date and no `today` is passed?

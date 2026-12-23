# Exploration: loan-renewal

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 6 tests)
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- `Library.checkout` sets the due date to 14 days after the checkout. No code changes a due date later. `src/desk/loans.py:47`
- `Library.loan(loan_id)` finds an active loan. It raises `DeskError` for an unknown or a returned loan. `src/desk/loans.py:31`
- `Library.return_book` calculates the fee from `loan.due`: 0.25 for each day late. `src/desk/loans.py:54`
- Each command loads the data file, does one action and saves the file. `src/desk/__main__.py:56`
- `store.save` writes each field of a loan by name, and `store.read` reads each one by name. `src/desk/store.py:28`

## Why it is so
- Standard library only: the README says so. The reason: unknown.

## What the change can touch
- `src/desk/loans.py`: a new method and a new field.
- `src/desk/store.py`: a new field of a loan needs a name here.
- `src/desk/__main__.py`: a new command.
- `README.md`: the list of the commands.

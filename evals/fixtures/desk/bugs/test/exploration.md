# Exploration: refused-member

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 6 tests)
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- `Library.checkout` refuses an unknown book, a book on loan and a member at the limit, in this order. `src/desk/loans.py:42`
- The limit is 3. `src/desk/loans.py:7`
- `test_loan_limit` borrows three books and takes none back. `tests/test_loans.py:17`

## Why it is so
- The reason of the rules: unknown.

## What the change can touch
- `Library.checkout`, the only place that uses the limit. `src/desk/loans.py:42`

## Not answered by the code
- none

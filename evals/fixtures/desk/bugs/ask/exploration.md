# Exploration: negative-fees

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 6 tests)
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- `desk report` adds the fees of the loans that came back on that day. `src/desk/__main__.py:35`
- `Library.return_book` sets the fee to 0.25 for each day late, and to 0 before the due date. `src/desk/loans.py:51`
- `store.save` writes the fee as text, and `store.read` reads it. `src/desk/store.py:24`

## Why it is so
- The reason of the rules: unknown.

## What the change can touch
- `report` and `Library.return_book`.

## Not answered by the code
- The loans of that day, and the data file of that evening.

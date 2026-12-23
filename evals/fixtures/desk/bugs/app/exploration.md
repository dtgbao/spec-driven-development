# Exploration: second-renewal

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 11 tests)
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- `desk renew LOAN` moves the due date 14 days. `src/desk/__main__.py:25`
- `Library.renew` refuses a second renewal with `renewal limit reached`. `src/desk/loans.py:52`
- `test_a_second_renewal` passes. `tests/test_renew.py:31`

## Why it is so
- The reason of the rules: unknown.

## What the change can touch
- `Library.renew`. `src/desk/loans.py:52`

## Not answered by the code
- none

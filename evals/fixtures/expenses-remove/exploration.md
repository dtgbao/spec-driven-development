# Exploration: remove-expense

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 16 tests)
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- `Report.expenses` maps an expense id to its `Expense`. No method takes an expense out. `src/expenses/reports.py:19`
- `Report.add` refuses a submitted report, then an id that the report has. `src/expenses/reports.py:22`
- `Report.attach_receipt` refuses a submitted report with `report is submitted: <report id>`. Then it refuses an unknown id with `unknown expense: <expense id>`. `src/expenses/reports.py:31`
- Both errors are `ReportError`, with the code `report`. `src/expenses/errors.py:23`
- `Report.submit` refuses a report if an expense has no receipt. `src/expenses/reports.py:37`
- `Report.total` adds the amounts of `expenses` at each call. An empty report gives `0.00`. `src/expenses/reports.py:43`

## Why it is so
- Standard library only, because finance installs the app on a server with no package index. 50be494
- A receipt is only a key in the report. The class does not read the file. `src/expenses/reports.py:30`
- Why a submitted report cannot change: unknown.

## What the change can touch
- `Report`, the only owner of `expenses`. `src/expenses/reports.py:16`
- `Report.total` and `Report.submit`, the only readers of `expenses`.

## Not answered by the code
- What happens to an expense that has a receipt, and to its stored file.

# Implementation Plan: late-fee-due-date

## Overview
Task 1 makes the due-date return free with the one-line fix, and tasks 2 and 3 are guards for the unchanged behavior, so all three are in wave 0 with no file in common. Task 4 runs the full suite after them and names the proof of the safety fact.

## Tasks

- [ ] 1. A book returned on its due date is charged 0.00
  - Acceptance: `late_fee(date(2026, 3, 15), date(2026, 3, 15))` gives `Decimal("0.00")`, and `return_book` on the due date returns 0.00 and stores 0.00 in `Loan.fee`
  - Acceptance: `fees_on` for a day with one due-date return and one return 1 day late gives `Decimal("0.25")`
  - Acceptance: for each `returned` from `due - 30 days` to `due`, `late_fee(due, returned)` gives `Decimal("0.00")`
  - _Kind: behavior_
  - _Bugfix: 1.1, 1.2, 2.1, 2.2, 3.4, 3.5_
  - _Design: Fix Implementation; Components and Interfaces; Test Cases; Correctness Properties; S1; S2; S3; TC-1; TC-2; TC-11; P1_
  - _Files: src/lending/loans.py, tests/test_due_date_fee.py_
  - _Depends on: none_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_due_date_fee`_
  - [ ] 1.1 Write the failing tests TC-1, TC-2, TC-11 and P1 in `tests/test_due_date_fee.py`. Before the fix, TC-1 and TC-2 give 0.25, TC-11 gives 0.50, and P1 fails at `returned == due`.
  - [ ] 1.2 In `src/lending/loans.py:30`, change `if days_late < 0:` to `if days_late <= 0:`. Keep line 32 as it is.

- [ ] 2. A book returned late keeps the one-day minimum
  - Acceptance: a return 1 day late gives 0.25 from `return_book`, from `Loan.fee` and from `late_fee` (TC-3, TC-7)
  - Acceptance: a return 2 days late gives 0.50, and a return 3 days late gives 0.75, from `return_book` and from `late_fee` (TC-4, TC-5, TC-8, TC-9)
  - Acceptance: for each `n` from 1 to 30, `late_fee(due, due + timedelta(days=n))` gives `Decimal("0.25") * n` with 2 decimal places
  - _Kind: guard_
  - _Bugfix: 3.1, 3.2, 3.3_
  - _Design: Blast Radius; Test Cases; Correctness Properties; S1; S2; TC-3; TC-4; TC-5; TC-7; TC-8; TC-9; P2_
  - _Files: tests/test_late_fee_guard.py_
  - _Depends on: none_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_late_fee_guard`_
  - [ ] 2.1 Write the tests TC-3, TC-4, TC-5, TC-7, TC-8, TC-9 and P2 in `tests/test_late_fee_guard.py`. They pass before the fix and after it.

- [ ] 3. Early returns, return errors and the due date stay the same
  - Acceptance: a return 1 day before the due date gives 0.00 from `return_book` and from `late_fee` (TC-6, TC-10)
  - Acceptance: a second return of loan 1 raises `LoanError("loan already returned: 1")`, and a return of loan 99 raises `LoanError("unknown loan: 99")` (TC-12, TC-13)
  - Acceptance: a checkout on 2026-03-01 sets `loan.due` to 2026-03-15 (TC-14)
  - _Kind: guard_
  - _Bugfix: 3.4, 3.6, 3.7, 3.8_
  - _Design: Error Handling; Test Cases; S1; S2; TC-6; TC-10; TC-12; TC-13; TC-14_
  - _Files: tests/test_return_guard.py_
  - _Depends on: none_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_return_guard`_
  - [ ] 3.1 Write the tests TC-6, TC-10, TC-12, TC-13 and TC-14 in `tests/test_return_guard.py`. They pass before the fix and after it.

- [ ] 4. The full suite and the blast-radius checks pass
  - Acceptance: all tests pass, the 7 tests from before the change included
  - Acceptance: TC-3 passes, so a return 1 day late still gives 0.25
  - _Kind: final_
  - _Design: Blast Radius; TC-3_
  - _Depends on: 1, 2, 3_
  - _Verify: `PYTHONPATH=src python3 -m unittest discover -s tests`_

## Notes
- Each S1 and S3 test starts from a new `Library` with a `Catalog` that has the books `isbn-1` and `isbn-2`. The first loan has ID 1.
- `hypothesis` is not installed. Check P1 and P2 with a loop in `unittest`.
- Import `late_fee` from `lending.loans`. The package `lending` does not export it.
- Do not change `tests/test_loans.py`, `tests/test_report.py`, `src/lending/report.py`, `DAILY_FEE` or `LOAN_DAYS`.

## Task Dependency Graph

```json
{"waves": [{"id": 0, "tasks": ["1", "2", "3"]}, {"id": 1, "tasks": ["4"]}]}
```

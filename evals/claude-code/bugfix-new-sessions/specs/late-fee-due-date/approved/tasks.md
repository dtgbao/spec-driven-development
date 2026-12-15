# Implementation Plan: late-fee-due-date

## Overview
Tasks 1 and 2 add guard tests for the fees and the report total that must not change, and these tests pass before the fix. Task 3 then writes the failing due-date tests and reverts `late_fee` to `DAILY_FEE * days_late`, and task 4 runs the full suite.

## Tasks

- [ ] 1. Late, early and invalid returns keep their fees and errors
  - Acceptance: a return 1 day late costs 0.25 and a return 3 days late costs 0.75
  - Acceptance: a return 1 day or 5 days early costs 0.00
  - Acceptance: a second return and an unknown loan ID raise `LoanError`, and the second return keeps `loan.fee == Decimal("0.75")`
  - _Kind: guard_
  - _Bugfix: 3.1, 3.2, 3.3, 3.4, 3.7, 3.8_
  - _Design: Library.return_book; Error Handling; S1; TC-3, TC-4, TC-5, TC-6, TC-9, TC-10; P2_
  - _Files: tests/test_loans.py_
  - _Depends on: none_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_loans.LoanTests.test_one_day_late_fee tests.test_loans.LoanTests.test_late_return_fee tests.test_loans.LoanTests.test_one_day_early_is_free tests.test_loans.LoanTests.test_early_return_is_free tests.test_loans.LoanTests.test_double_return_keeps_fee tests.test_loans.LoanTests.test_unknown_loan`_
  - [ ] 1.1 Write the test `test_one_day_late_fee` for TC-3 (the safety fact). Confirm that it passes before the fix.
  - [ ] 1.2 Write the tests `test_one_day_early_is_free` (TC-5), `test_double_return_keeps_fee` (TC-9) and `test_unknown_loan` (TC-10). Confirm that they pass before the fix.
  - [ ] 1.3 Keep the tests `test_late_return_fee` (TC-4) and `test_early_return_is_free` (TC-6) as they are. Confirm that they pass.

- [ ] 2. The end-of-day total stays the sum of the stored fees
  - Acceptance: one return 2 days late on 2026-03-17 gives `fees_on` 0.50 for that day
  - Acceptance: `fees_on` gives a stored `loan.fee` of 9.99 and recomputes no fee
  - _Kind: guard_
  - _Bugfix: 3.5, 3.6_
  - _Design: Data Models; S2; TC-7, TC-8; P3_
  - _Files: tests/test_report.py_
  - _Depends on: none_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_report.ReportTests.test_fees_on_sums_one_day tests.test_report.ReportTests.test_fees_on_reads_stored_fee`_
  - [ ] 2.1 Write the test `test_fees_on_reads_stored_fee` for TC-8. Confirm that it passes before the fix.
  - [ ] 2.2 Keep the test `test_fees_on_sums_one_day` (TC-7) as it is. Confirm that it passes.

- [ ] 3. A book returned on its due date is free
  - Acceptance: `return_book` on the due date returns 0.00 and stores 0.00 in `loan.fee`
  - Acceptance: `fees_on` for a day with only a due-date return gives 0.00
  - _Kind: behavior_
  - _Bugfix: 1.1, 1.2, 2.1, 2.2_
  - _Design: Root Cause; Fix Implementation; late_fee; S1; S2; TC-1, TC-2; P1_
  - _Files: src/lending/loans.py, tests/test_loans.py, tests/test_report.py_
  - _Depends on: 1, 2_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_loans.LoanTests.test_due_date_return_is_free tests.test_report.ReportTests.test_fees_on_due_date_return_is_free`_
  - [ ] 3.1 Write the failing tests `test_due_date_return_is_free` (TC-1) in `tests/test_loans.py` and `test_fees_on_due_date_return_is_free` (TC-2) in `tests/test_report.py`. Confirm that each fails with 0.25.
  - [ ] 3.2 Change `src/lending/loans.py:32` to `return (DAILY_FEE * days_late).quantize(Decimal("0.01"))`. Change no other line.

- [ ] 4. The full suite and the blast-radius checks pass
  - Acceptance: all tests pass, and TC-3 still gives 0.25 for a return 1 day late
  - _Kind: final_
  - _Design: Blast Radius; TC-3_
  - _Depends on: 1, 2, 3_
  - _Verify: `PYTHONPATH=src python3 -m unittest discover -s tests`_

## Notes
- Each new test gets its loan from `checkout("m1", "isbn-1", date(2026, 3, 1))`, so `due == date(2026, 3, 15)`.
- Do not change `DAILY_FEE`, the guard at `src/lending/loans.py:30`, `return_book` or `fees_on`. Do not correct or refund past fees.

## Task Dependency Graph

```json
{"waves": [{"id": 0, "tasks": ["1", "2"]}, {"id": 1, "tasks": ["3"]}, {"id": 2, "tasks": ["4"]}]}
```

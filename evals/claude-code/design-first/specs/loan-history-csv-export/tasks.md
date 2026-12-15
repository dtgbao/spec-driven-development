# Implementation Plan: loan-history-csv-export

## Overview
Task 1 makes `loans_to_csv` with the header row and the row of an active loan, and task 2 then locks the safety fact before more code changes. Tasks 3 and 4 add the returned loan and the unknown isbn, task 5 locks the quoting of text cells, and task 6 runs the full suite.

## Notes
- Use the stdlib only: `csv`, `io` and `decimal`. Do not read the clock. Each test uses fixed dates, as `tests/test_report.py:8` does.
- Tests import `from lending.export import HEADER, loans_to_csv`. Do not change `src/lending/__init__.py`.
- All test classes are in `tests/test_export.py`. Each class has a `setUp` that builds a `Catalog` with `Book("isbn-1", "Title 1", "Author 1")`, `Book("isbn-2", "Title 2", "Author 2")` and `Book("isbn-3", "Title 3", "Author 3")`, as `tests/test_report.py:12-16` does.

## Tasks

- [x] 1. An active loan gives one CSV row under the header
  - Acceptance: `loans_to_csv([], catalog)` returns `"loan_id,member_id,isbn,title,start,due,returned,fee\r\n"`
  - Acceptance: an active loan gives the row `1,m1,isbn-1,Title 1,2026-03-01,2026-03-15,,\r\n` after the header row
  - _Kind: behavior_
  - _Requirements: 1.1, 1.2, 1.4, 2.1, 2.2, 2.3, 3.1, 3.2_
  - _Design: Systems Touched; `lending.export.HEADER`; `lending.export.loans_to_csv`; Seams; S1; TC-1, TC-2_
  - _Files: src/lending/export.py, tests/test_export.py_
  - _Depends on: none_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_export.ActiveLoanRowTests`_
  - [x] 1.1 Write the failing tests TC-1 and TC-2 in the class `ActiveLoanRowTests`
  - [x] 1.2 Make `src/lending/export.py` with `HEADER` and `loans_to_csv`. Use `csv.writer` on an `io.StringIO`. Write the `loan_id`, `member_id`, `isbn`, `title`, `start` and `due` cells, and empty `returned` and `fee` cells. Do not write the returned date, the fee or the empty title for an unknown isbn yet: tasks 3 and 4 add them

- [x] 2. The export leaves the loans of the library the same
  - Acceptance: after `loans_to_csv(library.loans(), library.catalog)`, `library.loans()` equals its copy from before the call
  - Acceptance: `fees_on(library, D(3, 17))` is `Decimal("0.50")` after the call
  - _Kind: guard_
  - _Requirements: 5.1_
  - _Design: Blast Radius; Seams; S2; TC-9_
  - _Files: tests/test_export.py_
  - _Depends on: 1_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_export.LoansUnchangedTests`_
  - [x] 2.1 Write the test TC-9 in the class `LoansUnchangedTests`. It uses `Library.checkout`, `Library.return_book` and `lending.report.fees_on`. It passes with the code of task 1. If it fails, stop and report: the export changes a loan

- [x] 3. A returned loan shows its return date with a fee of 2 decimals
  - Acceptance: a loan returned on time gives `2026-03-10,0.00` in the `returned` and `fee` cells
  - Acceptance: a fee of `Decimal("0.75")` gives `0.75`, and a fee of `Decimal("0.5")` gives `0.50`
  - _Kind: behavior_
  - _Requirements: 2.4, 2.5_
  - _Design: `lending.export.loans_to_csv`; Error Handling; Seams; TC-3, TC-4, TC-7_
  - _Files: src/lending/export.py, tests/test_export.py_
  - _Depends on: 2_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_export.ReturnedLoanRowTests`_
  - [x] 3.1 Write the failing tests TC-3, TC-4 and TC-7 in the class `ReturnedLoanRowTests`
  - [x] 3.2 Write `loan.returned.isoformat()` in the `returned` cell and `str(loan.fee.quantize(Decimal("0.01")))` in the `fee` cell when `loan.returned` is not `None`. Keep the empty cells for an active loan

- [x] 4. A loan with an unknown isbn keeps its row with an empty title
  - Acceptance: an active loan with the isbn `isbn-9` gives `4,m3,isbn-9,,2026-03-01,2026-03-15,,\r\n`
  - Acceptance: the rows follow the order of `loans`, and the row of the unknown isbn stays at its position
  - _Kind: behavior_
  - _Requirements: 1.3, 3.3, 3.4_
  - _Design: `lending.export.loans_to_csv`; Error Handling; Seams; TC-5, TC-6_
  - _Files: src/lending/export.py, tests/test_export.py_
  - _Depends on: 3_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_export.UnknownIsbnRowTests`_
  - [x] 4.1 Write the failing tests TC-5 and TC-6 in the class `UnknownIsbnRowTests`. TC-6 uses the loans of TC-4, TC-2, TC-5 and TC-3
  - [x] 4.2 Write `""` in the `title` cell when `catalog.find(loan.isbn)` returns `None`, and keep the row

- [x] 5. The text cells keep their text
  - Acceptance: the title `Cats, "Dogs"` gives `"Cats, ""Dogs"""`, and the member id `=1+1` gives `=1+1`
  - Acceptance: for each loan list of the property test, `csv.reader` reads back the header row and the `loan_id`, `member_id` and `isbn` cells of each loan
  - _Kind: guard_
  - _Requirements: 1.3, 2.1, 4.1, 4.2_
  - _Design: `lending.export.loans_to_csv`; Error Handling; Seams; TC-8; P1_
  - _Files: tests/test_export.py_
  - _Depends on: 4_
  - _Verify: `PYTHONPATH=src python3 -m unittest tests.test_export.TextCellTests`_
  - [x] 5.1 Write the test TC-8 in the class `TextCellTests`. It adds `Book("isbn-7", 'Cats, "Dogs"', "A")` to the catalog
  - [x] 5.2 Write the test of Property 1 in the class `TextCellTests`. Use the stdlib only: loop with `subTest` over a fixed list of texts with a comma, a quote, a line break and a leading `=`, `+`, `-` or `@`. Both tests pass with the `csv.writer` of task 1. If one fails, stop and report

- [x] 6. The full suite and the blast-radius checks pass
  - Acceptance: all tests pass
  - Acceptance: outside `.specs/`, `git status` shows only the new files `src/lending/export.py` and `tests/test_export.py`
  - _Kind: final_
  - _Design: Blast Radius; TC-9_
  - _Depends on: 5_
  - _Verify: `PYTHONPATH=src python3 -m unittest discover -s tests`_

## Task Dependency Graph

```json
{"waves": [{"id": 0, "tasks": ["1"]}, {"id": 1, "tasks": ["2"]}, {"id": 2, "tasks": ["3"]}, {"id": 3, "tasks": ["4"]}, {"id": 4, "tasks": ["5"]}, {"id": 5, "tasks": ["6"]}]}
```

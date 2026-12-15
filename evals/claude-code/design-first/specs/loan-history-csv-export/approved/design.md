# Design Document: loan-history-csv-export

## Introduction
**Outcome:** A pure function `loans_to_csv(loans, catalog) -> str` in a new module `src/lending/export.py` returns the loan history as CSV text: a header row, then one row per loan in the order of `loans`, with columns `loan_id, member_id, isbn, title, start, due, returned, fee`.
**User:** The branch manager, who opens the CSV in a spreadsheet at the end of each month to see which titles are borrowed most. Today the clerk copies the loans by hand.
**Why now:** The monthly copy by hand is done by the clerk today; the export replaces it.
**Success:** A test builds a `Catalog` and loans (active, returned on time, returned late, unknown isbn) and checks the exact string: header and column order, ISO 8601 dates, fee with 2 decimals, `\r\n` line endings, empty `returned` and `fee` cells for an active loan, empty title and a kept row for an unknown isbn.
**Constraint:** Pure function, no file writing and no clock; stdlib only (`csv`); the catalog is passed in as a second argument; the isbn stays next to the title; text cells are written as they are.
**Out of scope:** Writing files or any caller (CLI), filtering by member or date, spreadsheet formula-injection guard, changes to `Loan` or `Library`.

## Overview
A new module `src/lending/export.py` has one function, `loans_to_csv(loans, catalog)`. It writes a header row and one row per loan with `csv.writer` into an `io.StringIO`, and returns the text. It only reads each `Loan` and calls `Catalog.find`. It changes no state.

## Architecture
One new module reads two existing types. No existing module changes.

```
caller ──loans: list[Loan], catalog: Catalog──> lending.export.loans_to_csv ──> str
                                                    │ reads Loan fields (loans.py:17-25)
                                                    └ calls Catalog.find(isbn) (catalog.py:20)
```

`Library.loans()` (`src/lending/loans.py:41`) returns a new list of all loans in insertion order. A caller can pass it, with `library.catalog` (`src/lending/loans.py:37`), with no change to `Library`.

## Systems Touched
| System | File | Change |
|---|---|---|
| Export | `src/lending/export.py` | New module with `HEADER` and `loans_to_csv` |
| Export tests | `tests/test_export.py` | New test module. It follows `tests/test_report.py:1-16` |
| Loans | `src/lending/loans.py:17-25` | None. The function reads the `Loan` fields |
| Library | `src/lending/loans.py:41` | None. `loans()` is the source of the loan history for a caller |
| Catalog | `src/lending/catalog.py:20` | None. The function calls `find`, which returns `None` for an unknown isbn |
| Report | `src/lending/report.py:8-14` | None. It reads the same loans, and the export does not change them |
| Package API | `src/lending/__init__.py:1-4` | None. `export` is not re-exported, as `report` is not. Tests import `lending.export` |

## Alternatives Considered
### Shape A: Pure function in a separate module (selected)
```python
# src/lending/export.py
HEADER: list[str]
def loans_to_csv(loans: list[Loan], catalog: Catalog) -> str: ...
```
### Shape B: Method on Library
```python
# src/lending/loans.py
class Library:
    def loans_csv(self) -> str: ...  # reads self._loans and self.catalog
```
**Reason:** Shape B changes `Library`, which the intent puts out of scope. It puts the CSV format into the module that owns the lending rules. It also fixes the input to all loans of one library, so a caller cannot export a list that it selected. Shape A follows `report.py`: a separate module that reads loans and returns a value, with no I/O. The caller gives the data, and the function owns only the format.

## Components and Interfaces
### `lending.export.HEADER`
```python
HEADER: list[str] = ["loan_id", "member_id", "isbn", "title", "start", "due", "returned", "fee"]
```

### `lending.export.loans_to_csv`
```python
import csv
import io
from decimal import Decimal

from .catalog import Catalog
from .loans import Loan

def loans_to_csv(loans: list[Loan], catalog: Catalog) -> str:
    """The loans as CSV text: a header row, then one row per loan in the order of loans."""
```

**Preconditions:** Each item of `loans` is a `Loan`. `catalog` is a `Catalog`.

**Algorithm:**
1. Make `out = io.StringIO()` and `writer = csv.writer(out)`. The default dialect `excel` writes `\r\n` after each row and quotes a cell only if it has a comma, a quote or a line break.
2. Write `HEADER`.
3. For each `loan` in `loans`, in order, write this row:

| Column | Cell |
|---|---|
| `loan_id` | `str(loan.id)` |
| `member_id` | `loan.member_id`, as it is |
| `isbn` | `loan.isbn`, as it is |
| `title` | `book.title` for `book = catalog.find(loan.isbn)`; `""` if `book is None` |
| `start` | `loan.start.isoformat()` |
| `due` | `loan.due.isoformat()` |
| `returned` | `loan.returned.isoformat()`; `""` if `loan.returned is None` |
| `fee` | `str(loan.fee.quantize(Decimal("0.01")))`; `""` if `loan.returned is None` |

4. Return `out.getvalue()`.

**Result:** A `str`. For an empty `loans`, the result is the header row only.

**Errors:** None of its own. See Error Handling.

## Data Models
No new field and no stored data. `HEADER` is a module constant, and `export.py` owns it. `Loan` (`src/lending/loans.py:17-25`) and `Book` (`src/lending/catalog.py:4-8`) do not change. The output string has no owner after the function returns.

## Error Handling
| Condition | Response |
|---|---|
| `catalog.find(loan.isbn)` returns `None` | Write `""` in the `title` cell and keep the row |
| `loan.returned is None` (active loan) | Write `""` in the `returned` and `fee` cells |
| A text cell has a comma, a quote or a line break | `csv.writer` puts quotes around the cell and doubles each quote |
| A text cell starts with `=`, `+`, `-` or `@` | Write the cell as it is. No formula guard (out of scope) |
| `loan.fee` has more or less than 2 decimals | `quantize(Decimal("0.01"))` writes exactly 2 decimals |
| An item of `loans` is not a `Loan` | No check. The `AttributeError` of the item goes to the caller |

## Blast Radius
### Risks
- `src/lending/loans.py:17-25` A new `Loan` field does not go into the CSV, because the row lists its columns. A changed field name breaks `loans_to_csv`. The tests of `tests/test_export.py` find the break.
- `src/lending/loans.py:62-63` A loan from `Library` is mutable. If `loans_to_csv` changed a loan, `fees_on` and `on_loan` (`src/lending/report.py:8-14`) would give other values. The function only reads, and TC-9 proves it.
### Cleared
- `src/lending/__init__.py:1-4` No change, so the public API stays the same.
- `src/lending/report.py:8-14` It reads `returned` and `fee`. The export writes no field.
- `src/lending/loans.py:41` `loans()` returns a new list, so the export cannot change `Library._loans`.
- `README.md:3` No clock and no new dependency: `csv`, `io` and `decimal` are in the stdlib.

**Safety fact:** `loans_to_csv` changes no `Loan`: after the call, each loan of `Library.loans()` equals its copy from before the call, and `fees_on` gives the same value.
**Proof:** TC-9

## Testing Strategy
### Seams
- **S1**: `lending.export.loans_to_csv(loans, catalog)`, with `Loan` values that the test builds and a `Catalog` with `Book("isbn-1", "Title 1", "Author 1")`, `Book("isbn-2", "Title 2", "Author 2")` and `Book("isbn-3", "Title 3", "Author 3")`. Catches: wrong header, column order, date or fee format, line ending, active-loan cells, unknown-isbn title, row order, quoting. Misses: loans that `Library` makes.
- **S2**: `Library.checkout` and `Library.return_book`, then `loans_to_csv(library.loans(), library.catalog)` and `lending.report.fees_on`. Catches: a change to a loan by the export. Misses: format defects that S1 catches.

A test builds a loan with an unknown isbn as a `Loan` value, because `Library.checkout` refuses an unknown isbn (`src/lending/loans.py:45-46`).

In the cases, `D(m, d)` is `date(2026, m, d)`, `H` is `"loan_id,member_id,isbn,title,start,due,returned,fee\r\n"`, and `active(n, m, isbn)` is `Loan(n, m, isbn, D(3, 1), D(3, 15))`.

### Test Cases
| ID | Seam | Input | Expected | Criteria |
|---|---|---|---|---|
| TC-1 | S1 | `loans_to_csv([], catalog)` | `"loan_id,member_id,isbn,title,start,due,returned,fee\r\n"` | 1.1, 1.2, 1.4 |
| TC-2 | S1 | `[active(1, "m1", "isbn-1")]` | `H + "1,m1,isbn-1,Title 1,2026-03-01,2026-03-15,,\r\n"` | 1.4, 2.1, 2.2, 2.3, 3.1, 3.2 |
| TC-3 | S1 | `[Loan(2, "m2", "isbn-2", D(3, 1), D(3, 15), D(3, 10), Decimal("0.00"))]` | `H + "2,m2,isbn-2,Title 2,2026-03-01,2026-03-15,2026-03-10,0.00\r\n"` | 2.4, 2.5 |
| TC-4 | S1 | `[Loan(3, "m1", "isbn-3", D(3, 1), D(3, 15), D(3, 18), Decimal("0.75"))]` | `H + "3,m1,isbn-3,Title 3,2026-03-01,2026-03-15,2026-03-18,0.75\r\n"` | 2.4, 2.5 |
| TC-5 | S1 | `[active(4, "m3", "isbn-9")]` | `H + "4,m3,isbn-9,,2026-03-01,2026-03-15,,\r\n"` | 3.3, 3.4 |
| TC-6 | S1 | The loans of TC-4, TC-2, TC-5 and TC-3, in that order | `H` + the row of TC-4 + the row of TC-2 + the row of TC-5 + the row of TC-3 | 1.3, 3.4 |
| TC-7 | S1 | `[Loan(5, "m1", "isbn-1", D(3, 1), D(3, 15), D(3, 17), Decimal("0.5"))]` | `H + "5,m1,isbn-1,Title 1,2026-03-01,2026-03-15,2026-03-17,0.50\r\n"` | 2.5 |
| TC-8 | S1 | `[active(6, "=1+1", "isbn-7")]` with `Book("isbn-7", 'Cats, "Dogs"', "A")` added to the catalog | `H + '6,=1+1,isbn-7,"Cats, ""Dogs""",2026-03-01,2026-03-15,,\r\n'` | 4.1, 4.2 |
| TC-9 | S2 | `checkout("m1", "isbn-1", D(3, 1))`, `return_book(1, D(3, 17))`, `checkout("m2", "isbn-2", D(3, 1))`; `before = [copy.copy(l) for l in library.loans()]`; then `loans_to_csv(library.loans(), library.catalog)` | `library.loans() == before`, and `fees_on(library, D(3, 17)) == Decimal("0.50")` | 5.1 |

## Correctness Properties
### Property 1: Round trip of rows
*For any* list of `Loan` values whose `member_id` and `isbn` are any text (with commas, quotes, line breaks or a leading `=`), `list(csv.reader(io.StringIO(loans_to_csv(loans, catalog))))` has `len(loans) + 1` rows. Row 0 equals `HEADER`. For each `i`, row `i + 1` has 8 cells, cell 0 is `str(loans[i].id)`, cell 1 is `loans[i].member_id`, and cell 2 is `loans[i].isbn`.

**Validates: Requirements 1.3, 2.1, 4.1**

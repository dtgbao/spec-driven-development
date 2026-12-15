# Requirements Document

## Introduction

The confirmed intent is in the Introduction of `design.md`: the branch manager gets the loan history as CSV text from `loans_to_csv(loans, catalog)`, and the clerk does not copy the loans by hand.

## Glossary

- **Loan**: One record of `lending.loans.Loan`, with the fields `id`, `member_id`, `isbn`, `start`, `due`, `returned` and `fee`.
- **Active loan**: A Loan with `returned` equal to `None`.
- **Returned loan**: A Loan with a date in `returned`.
- **Catalog**: The `lending.catalog.Catalog` that the caller gives as the second argument. `Catalog.find(isbn)` gives the `Book` or `None`.
- **Unknown isbn**: An isbn for which `Catalog.find` gives `None`.
- **loans_to_csv**: The function `lending.export.loans_to_csv(loans, catalog)`. It returns a `str`.
- **Header row**: The first row of the result: `loan_id,member_id,isbn,title,start,due,returned,fee`.
- **Row**: One line of the result, with its line ending.
- **Cell**: One value of a row, between commas.
- **Text cell**: The `member_id`, `isbn` or `title` cell.

## Requirements

### Requirement 1: Get the loan history as CSV text

**User Story:** As a branch manager, I want the loan history as CSV text with a fixed header and one row for each loan, so that I can open it in a spreadsheet at the end of the month.

#### Acceptance Criteria

1.1 THE loans_to_csv function SHALL return the header row `loan_id,member_id,isbn,title,start,due,returned,fee` as the first row.

1.2 WHEN `loans` is an empty list, THE loans_to_csv function SHALL return exactly `"loan_id,member_id,isbn,title,start,due,returned,fee\r\n"`.

1.3 WHEN `loans` has N loans, THE loans_to_csv function SHALL return N rows after the header row, one row for each loan, in the order of `loans`.

1.4 THE loans_to_csv function SHALL end each row, the header row included, with `\r\n`.

### Requirement 2: See the data of each loan

**User Story:** As a branch manager, I want each row to show the loan, the member, the book and the dates and fee, so that I can see which titles are borrowed most.

#### Acceptance Criteria

2.1 THE loans_to_csv function SHALL write the `id`, `member_id` and `isbn` of the loan in the `loan_id`, `member_id` and `isbn` cells of its row.

2.2 WHEN the Catalog has a book for the isbn of the loan, THE loans_to_csv function SHALL write the title of that book in the `title` cell.

2.3 THE loans_to_csv function SHALL write the `start` and `due` dates of the loan in ISO 8601 form `YYYY-MM-DD` (for example `2026-03-01`).

2.4 WHEN the loan is a returned loan, THE loans_to_csv function SHALL write its `returned` date in ISO 8601 form `YYYY-MM-DD` in the `returned` cell.

2.5 WHEN the loan is a returned loan, THE loans_to_csv function SHALL write its fee with exactly 2 decimals in the `fee` cell (`0.00` for `Decimal("0.00")`, `0.75` for `Decimal("0.75")`, `0.50` for `Decimal("0.5")`).

### Requirement 3: See active loans and books that the catalog does not know

**User Story:** As a branch manager, I want active loans and loans of unknown books to stay in the CSV with empty cells for the absent data, so that the count of loans for each title is complete.

#### Acceptance Criteria

3.1 WHEN the loan is an active loan, THE loans_to_csv function SHALL write an empty `returned` cell in its row.

3.2 WHEN the loan is an active loan, THE loans_to_csv function SHALL write an empty `fee` cell in its row.

3.3 IF the isbn of the loan is an unknown isbn, THEN THE loans_to_csv function SHALL write an empty `title` cell in its row.

3.4 IF the isbn of the loan is an unknown isbn, THEN THE loans_to_csv function SHALL keep the row of the loan, with its other cells, at its position in the order of `loans`.

### Requirement 4: Keep the text cells as they are

**User Story:** As a branch manager, I want each text cell to show the same text as the loan and the catalog, so that the spreadsheet shows the true member ids, isbns and titles.

#### Acceptance Criteria

4.1 WHEN a text cell has a comma, a quote or a line break, THE loans_to_csv function SHALL put quotes around the cell and double each quote in it (title `Cats, "Dogs"` gives `"Cats, ""Dogs"""`).

4.2 WHEN a text cell starts with `=`, `+`, `-` or `@`, THE loans_to_csv function SHALL write the cell with the same text (member id `=1+1` gives `=1+1`).

### Requirement 5: Keep the loans the same

**User Story:** As a branch manager, I want the export to leave the loans as they are, so that the end-of-day fee total for the desk stays correct.

#### Acceptance Criteria

5.1 WHEN loans_to_csv returns, THE loans of `Library.loans()` SHALL each equal their copy from before the call.

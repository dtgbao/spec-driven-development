# Bugfix Requirements Document

## Introduction

A member who returns a book on its due date is charged a fee of 0.25. The book is not late, so the fee must be 0.00. The member and the desk staff who charge the fee see the wrong amount.

**Outcome:** A book returned exactly on its due date is charged 0.00 instead of 0.25.
**User:** A member who returns a book exactly on the due date (and the desk staff who charge the fee).
**Why now:** Reported bug: the one-day minimum added in 6ced34b charges 0.25 on the due date, which is not late.
**Success:** A test returns a book on its due date and `late_fee`/`return_book` gives 0.00. A return 1 day late still gives 0.25, 2 days late 0.50, 3 days late 0.75, and an early return 0.00.
**Constraint:** Late books keep the one-day minimum. Only the due date itself becomes free. The daily report `fees_on` follows from the stored fee and needs no change.
**Out of scope:** Correcting fees already stored for past due-date returns, and any change to `DAILY_FEE`, `LOAN_DAYS` or the report.

**Reproduction Steps:**

1. Create a `Library` with a `Catalog` that has the book `isbn-1`. Call `checkout("m1", "isbn-1", date(2026, 3, 1))`. The loan due date is 2026-03-15.
2. Call `return_book(loan.id, date(2026, 3, 15))`.
3. The call returns `Decimal("0.25")`, and `loan.fee` is `Decimal("0.25")`. These steps were run at commit 8664579 and gave this result. The cause is `max(days_late, 1)` with `days_late` = 0 in `src/lending/loans.py:32`.

## Glossary

- **Due date**: The date in `Loan.due`. `checkout` sets it to the checkout date plus `LOAN_DAYS` (14) days (`src/lending/loans.py:52`).
- **Days late**: `(returned - due).days` (`src/lending/loans.py:29`). It is 0 on the due date and negative before the due date.
- **Fee**: The `Decimal` that `late_fee` gives, with 2 decimal places. `return_book` stores it in `Loan.fee` and returns it (`src/lending/loans.py:63-64`).

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN `late_fee(due, returned)` is called with `returned` equal to `due`, THEN the system returns 0.25.

1.2 WHEN `return_book` is called for a loan on the due date of that loan, THEN the system returns 0.25 and stores 0.25 in `Loan.fee`.

### Expected Behavior (Correct)

2.1 WHEN `late_fee(due, returned)` is called with `returned` equal to `due`, THEN the system SHALL return 0.00.

2.2 WHEN `return_book` is called for a loan on the due date of that loan, THEN the system SHALL return 0.00 and store 0.00 in `Loan.fee`.

### Unchanged Behavior (Regression Prevention)

3.1 WHEN a book is returned 1 day after its due date, THEN the system SHALL CONTINUE TO give a fee of 0.25 from `late_fee` and from `return_book`, which is the one-day minimum.

3.2 WHEN a book is returned 2 days after its due date, THEN the system SHALL CONTINUE TO give a fee of 0.50 from `late_fee` and from `return_book`.

3.3 WHEN a book is returned 3 days after its due date, THEN the system SHALL CONTINUE TO give a fee of 0.75 from `late_fee` and from `return_book`.

3.4 WHEN a book is returned 1 day before its due date, THEN the system SHALL CONTINUE TO give a fee of 0.00 from `late_fee` and from `return_book`.

3.5 WHEN `fees_on(library, day)` is called, THEN the system SHALL CONTINUE TO give the sum of the stored `Loan.fee` of the loans with `returned` equal to `day`.

3.6 WHEN `return_book` is called for a loan that is already returned, THEN the system SHALL CONTINUE TO raise `LoanError` with the message "loan already returned: " followed by the loan ID.

3.7 WHEN `return_book` is called with a loan ID that does not exist, THEN the system SHALL CONTINUE TO raise `LoanError` with the message "unknown loan: " followed by the loan ID.

3.8 WHEN a member checks out a book on 2026-03-01, THEN the system SHALL CONTINUE TO set the due date to 2026-03-15.

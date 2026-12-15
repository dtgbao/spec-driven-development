# Bugfix Requirements Document

## Introduction

A book that a member returns exactly on its due date gets a late fee of 0.25. The member pays it, and the desk clerk must refund it by hand.

**Outcome:** A book returned exactly on its due date is charged 0.00 instead of 0.25.
**User:** Library members who return books on the due date, and the desk clerk who has been refunding them.
**Why now:** Two members complained at the desk this week, and the clerk had to give the 0.25 back by hand.
**Success:** A test that returns a book on the due date gets a fee of 0.00. Returns 1 or more days late still get 0.25 per day, with a minimum of 0.25.
**Constraint:** Late books keep the one-day minimum of 0.25. Only a return on the due date itself becomes free.
**Out of scope:** Fees already charged stay as they are. No correction or refund of past fees.

**Reproduction Steps:**

1. Make a `Catalog` with `Book("isbn-1", "T", "A")` and a `Library` with it. Call `checkout("m1", "isbn-1", date(2026, 3, 1))`. The loan has `due == date(2026, 3, 15)`.
2. Call `return_book(loan.id, date(2026, 3, 15))`, then `fees_on(library, date(2026, 3, 15))`.
3. `return_book` returns `Decimal("0.25")` and `fees_on` returns `Decimal("0.25")`. The cause is `max(days_late, 1)` in `late_fee` (`src/lending/loans.py:32`): `days_late` is 0, so the fee is 1 day.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN a loan with due date 2026-03-15 is returned on 2026-03-15, THEN the system returns a fee of 0.25 from `return_book` and stores 0.25 in `Loan.fee`.

1.2 WHEN the only return on 2026-03-15 is a loan with due date 2026-03-15, THEN the system gives 0.25 from `fees_on(library, date(2026, 3, 15))`.

### Expected Behavior (Correct)

2.1 WHEN a loan with due date 2026-03-15 is returned on 2026-03-15, THEN the system SHALL return a fee of 0.00 from `return_book` and store 0.00 in `Loan.fee`. The desk confirmed on 2026-12-14 that a return on the due date is free. This replaces the desk request that 6ced34b recorded. The fix reverts 6ced34b: `late_fee` returns `DAILY_FEE * days_late` for `days_late >= 0`, as before that commit. The fix changes no other code.

2.2 WHEN the only return on 2026-03-15 is a loan with due date 2026-03-15, THEN the system SHALL give 0.00 from `fees_on(library, date(2026, 3, 15))`. The desk confirmed this end-of-day total on 2026-12-14. `fees_on` does not change. It gives 0.00 because it sums the fee that 2.1 stores.

### Unchanged Behavior (Regression Prevention)

3.1 WHEN a loan with due date 2026-03-15 is returned on 2026-03-16 (1 day late), THEN the system SHALL CONTINUE TO return a fee of 0.25. After the revert of 6ced34b, no separate rule gives this minimum: 1 day at 0.25 is 0.25. The one-day minimum stays in name only.

3.2 WHEN a loan with due date 2026-03-15 is returned on 2026-03-18 (3 days late), THEN the system SHALL CONTINUE TO return a fee of 0.75.

3.3 WHEN a loan with due date 2026-03-15 is returned on 2026-03-14 (1 day early), THEN the system SHALL CONTINUE TO return a fee of 0.00.

3.4 WHEN a loan with due date 2026-03-15 is returned on 2026-03-10 (5 days early), THEN the system SHALL CONTINUE TO return a fee of 0.00.

3.5 WHEN a member returns a book 2 days late on 2026-03-17 and no other book comes back that day, THEN the end-of-day total (`fees_on`) for 2026-03-17 SHALL CONTINUE TO be 0.50.

3.6 WHEN `fees_on` runs, THEN the system SHALL CONTINUE TO sum the fees stored in `Loan.fee` and recompute no fee.

3.7 WHEN `return_book` is called for a loan that is already returned, THEN the system SHALL CONTINUE TO raise `LoanError` and keep the stored `Loan.fee`.

3.8 WHEN `return_book` is called with an unknown loan ID, THEN the system SHALL CONTINUE TO raise `LoanError`.

**Outcome:** A book returned exactly on its due date is charged 0.00 instead of 0.25.
**User:** A member who returns a book exactly on the due date (and the desk staff who charge the fee).
**Why now:** Reported bug: the one-day minimum added in 6ced34b charges 0.25 on the due date, which is not late.
**Success:** A test returns a book on its due date and `late_fee`/`return_book` gives 0.00. A return 1 day late still gives 0.25, 2 days late 0.50, 3 days late 0.75, and an early return 0.00.
**Constraint:** Late books keep the one-day minimum. Only the due date itself becomes free. The daily report `fees_on` follows from the stored fee and needs no change.
**Out of scope:** Correcting fees already stored for past due-date returns, and any change to `DAILY_FEE`, `LOAN_DAYS` or the report.

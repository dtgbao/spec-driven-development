**Outcome:** `Library` can list the active loans of one member, sorted by due date.
**User:** The desk clerk, when members ask which books they have and when they are due.
**Why now:** The clerk now scrolls through all loans to answer.
**Success:** For a member id, a test gets a `list[Loan]` of only that member's loans with `returned is None`, ordered by due date and then loan id. A member with no active loans, or an unknown id, gets an empty list and no `LoanError`.
**Constraint:** Returns `Loan` objects, with no book title (the clerk knows the titles from the isbn). The caller passes no date and no clock is read.
**Out of scope:** Changing `checkout` or `report.on_loan` to share the new rule, overdue flags, a CLI or HTTP layer, and member validation.

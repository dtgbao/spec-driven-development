**Outcome:** A member can place a hold on a book that is on loan. When the book is returned it is kept for the first member in the queue for 3 days, then passes to the next member.
**User:** Members who want a book that is out, and the desk staff who take their calls.
**Why now:** The desk gets about 15 calls a day asking if a popular book is back, and the next copy goes to whoever calls at the right moment, not in a fair order.
**Success:** With several holds on one book, the member who asked first gets it on return. No other member can check it out during the 3 days. After 3 days uncollected, the next member in the queue gets it.
**Constraint:** Holds do not count toward the 3-loan limit. Collecting a held book uses the normal limit check. A hold is refused with a LoanError when the book is on the shelf, the member already has it on loan, the member already holds it, or the ISBN is not in the catalog.
**Out of scope:** Not discussed, so not decided: cancelling a hold, a cap on holds per member, hold reports for the desk, and saving holds across restarts (all state is in memory today).

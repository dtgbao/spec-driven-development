
Q: What problem does this solve, and who will use the list (for example, the desk at checkout or a report)?
A: The desk clerk. Members ask at the desk which books they have and when they are due. The clerk now scrolls through all loans.

Q: When a member has loans due on the same day, how should those be ordered, and what should the clerk see for each loan (just the Loan, or also the book title)?
A: Your guess is right: list of Loan, by due date, then loan id. The clerk knows the titles from the isbn.

Q: If the member id has no active loans, or no loans at all because it is unknown or mistyped, should the list be empty, or should it raise LoanError?
A: Empty list.

# Requirements Document

## Introduction

A member can place a hold on a book that is on loan. When the book comes back, the `Library` keeps it for the members who hold it, one at a time, in the order that they placed the holds.

**Outcome:** A member can place a hold on a book that is on loan. When the book is returned it is kept for the first member in the queue for 3 days, then passes to the next member.
**User:** Members who want a book that is out, and the desk staff who take their calls.
**Why now:** The desk gets about 15 calls a day asking if a popular book is back, and the next copy goes to whoever calls at the right moment, not in a fair order.
**Success:** With several holds on one book, the member who asked first gets it on return. No other member can check it out during the 3 days. After 3 days uncollected, the next member in the queue gets it.
**Constraint:** Holds do not count toward the 3-loan limit. Collecting a held book uses the normal limit check. A hold is refused with a LoanError when the book is on the shelf, the member already has it on loan, the member already holds it, or the ISBN is not in the catalog.
**Out of scope:** Not discussed, so not decided: cancelling a hold, a cap on holds per member, hold reports for the desk, and saving holds across restarts (all state is in memory today).

## Glossary

- **Library**: the `Library` class in `src/lending/loans.py`. It owns the loans, and after this change it also owns the holds.
- **Member**: a person who borrows books. The code knows a member only as the string `member_id`.
- **Book**: the one copy of a title, keyed by its ISBN in the `Catalog`. The branch has one copy of each book.
- **LoanError**: the exception that the `Library` raises when it refuses an operation.
- **Check out**: the call `Library.checkout(member_id, isbn, today)`. It creates a loan.
- **Return**: the call `Library.return_book(loan_id, today)`. The `today` of this call is the return day.
- **Active loan**: a loan that has no return day. The `Library` refuses a check out when the member has 3 active loans (`MAX_LOANS = 3`).
- **On loan**: a book that has an active loan.
- **Place a hold**: the call that a member uses to ask for a book. It takes the `member_id`, the ISBN and `today`.
- **Hold**: the request of one member for one book, so that the member gets the book when it comes back.
- **Hold queue**: all holds on one book, in the order of the calls that placed them. The `today` of a call does not change this order.
- **Hold state**: the hold queue of a book, and the member for whom the book is kept, if any. The code has no clock and no expiry call. Each call that reads the hold state takes `today`, and the `Library` works out the hold state for that day from the return day and the 3-day pickup windows.
- **Kept**: the state of a returned book that the `Library` reserves for one member. Only that member can check it out. A kept book is not on loan and not on the shelf.
- **Pickup window**: the 3 days on which a book is kept for one member: the day the book becomes kept for that member and the 2 days after it. Example: a book that becomes kept on 2026-03-15 is kept through 2026-03-17. On 2026-03-18 it passes on.
- **On the shelf**: a book that is in the catalog, not on loan and not kept. Any member can check it out.

## Requirements

### Requirement 1: Place a hold on a book that is out

**User Story:** As a member, I want to place a hold on a book that is on loan, so that I get the book in a fair order and I do not have to call the desk each day.

#### Acceptance Criteria

1.1 WHEN a member places a hold, on a day on which the book is on loan to another member, THE Library SHALL add the hold at the end of the hold queue of that book, after the holds of all earlier calls, also when the `today` of the call is before the `today` of an earlier call.

1.2 WHEN a member who has 3 active loans places a hold on a book that is on loan to another member, THE Library SHALL accept the hold.

1.3 WHEN a member places a hold, on a day on which the book is kept for another member (book returned on 2026-03-15 and kept for member A, hold by member B on 2026-03-16), THE Library SHALL add the hold at the end of the hold queue of that book.

1.4 IF a member places a hold on an ISBN that is not in the catalog, THEN THE Library SHALL raise a LoanError.

1.5 IF a member places a hold, on a day on which the book is on the shelf (book returned on 2026-03-15 with no hold, hold on 2026-03-16), THEN THE Library SHALL raise a LoanError.

1.6 IF a member places a hold on a book that is on loan to that same member, THEN THE Library SHALL raise a LoanError.

1.7 IF a member places a hold on a book on which that member already has a hold, THEN THE Library SHALL raise a LoanError.

1.8 IF the Library refuses a hold with a LoanError, THEN THE Library SHALL leave the hold queue of that book unchanged.

### Requirement 2: Keep a returned book for the first member in the queue

**User Story:** As a member who asked first, I want the returned book to be kept for me, so that no member who calls later can take it.

#### Acceptance Criteria

2.1 WHEN a book that has one or more holds is returned, THE Library SHALL keep the book for the member whose hold is first in the hold queue, with a pickup window from the return day through the second day after it (book returned on 2026-03-15, kept from 2026-03-15 through 2026-03-17).

2.2 WHEN a book that has no hold is returned, THE Library SHALL put the book on the shelf.

2.3 WHEN a member checks out a book with a `today` in the pickup window of that member (book returned on 2026-03-15, check out on 2026-03-15), THE Library SHALL create a loan for that member.

2.4 IF a member checks out a book with a `today` in the pickup window of another member (book returned on 2026-03-15 and kept for member A, check out by member B on 2026-03-16), THEN THE Library SHALL raise a LoanError.

2.5 WHEN a member checks out a book that is kept for that member, THE Library SHALL remove the hold of that member from the hold queue, so that the next return of the book keeps it for the next member in the hold queue.

2.6 IF the member for whom a book is kept checks out the book with a `today` before the first day of the pickup window of that member (book returned on 2026-03-15, check out on 2026-03-14), THEN THE Library SHALL raise a LoanError.

### Requirement 3: Pass the book to the next member after 3 days

**User Story:** As a member who is second in the queue, I want the book to pass to me when the first member does not collect it in 3 days, so that the book does not wait for a member who does not come.

#### Acceptance Criteria

3.1 WHEN a member checks out a kept book on the last day of the pickup window (book returned on 2026-03-15, check out on 2026-03-17), THE Library SHALL create a loan for that member.

3.2 WHEN a call has a `today` after the last day of the pickup window of a member and that member did not check out the book in the window, THE Library SHALL work out a hold state in which the hold of that member is not in the hold queue (book returned on 2026-03-15, hold gone for calls with a `today` of 2026-03-18 or later).

3.3 WHEN a call has a `today` after the last day of the pickup window of a member, that member did not check out the book in the window, and the hold queue has a next member, THE Library SHALL work out a hold state in which the book is kept for the next member, with a pickup window from the day after the old window ends through the second day after it (book returned on 2026-03-15, kept for the next member for calls with a `today` from 2026-03-18 through 2026-03-20).

3.4 IF a member checks out the book on the day after the end of the pickup window of that member and the book is now kept for the next member (book returned on 2026-03-15, check out on 2026-03-18), THEN THE Library SHALL raise a LoanError.

3.5 WHEN a call has a `today` after the last day of the pickup window of a member, that member did not check out the book in the window, and the hold queue has no other hold, THE Library SHALL work out a hold state in which the book is on the shelf (book returned on 2026-03-15, on the shelf for calls with a `today` of 2026-03-18 or later).

### Requirement 4: Keep holds out of the loan limit

**User Story:** As a member, I want my holds to stay out of my 3-loan limit, so that a hold does not stop me from borrowing a book that is on the shelf.

#### Acceptance Criteria

4.1 WHEN a member who has 2 active loans and one or more holds checks out a book that is on the shelf, THE Library SHALL create a loan for that member.

4.2 IF a member who has 3 active loans checks out a book that is kept for that member, THEN THE Library SHALL raise a LoanError.

4.3 IF the Library refuses with a LoanError the check out of a kept book by the member for whom it is kept, THEN THE Library SHALL keep the book for that member until the end of the pickup window.

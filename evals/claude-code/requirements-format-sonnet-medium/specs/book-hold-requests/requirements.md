# Requirements Document

## Introduction

Members can place a hold on a book that is on loan. Holds form a first-come first-served queue for each book. When the book is returned, the library keeps it for the first member in the queue for 3 days: the return day plus the 2 days after it. A different member who tries to check it out is refused with a `LoanError` ("book is held for another member"). If the first member does not collect the book in the window, the hold is dropped. The next member's 3 days then start on the day after the previous window ends. A member can also hold a book that is kept for another member, and the hold goes to the end of the queue.

### Business Context

The users are library members who place holds, and the desk staff who check books out. Members ring the desk about 15 times a day to ask if a popular book is back. The desk cannot give the next copy in a fair order, so whoever calls at the right moment gets it.

### Success Criteria

- A test places holds from three members on a book that is on loan, returns the book, and shows that only the first member can check it out during the 3-day window.
- After the window passes, only the second member can check it out.
- A hold is refused with a `LoanError` for a book on the shelf, a book the member already has on loan, a second hold by the same member on the same book, and an unknown ISBN.

### Constraints

- Holds do not count toward the 3-loan limit (`MAX_LOANS`).
- Collecting a held book uses the normal 3-loan limit.
- Callers pass `today`. The library has no clock.
- All errors are `LoanError`.
- `fees_on` and `on_loan` do not change.

### Out of Scope

- Cancelling a hold.
- A cap on holds per member.
- Notifications.
- Saving holds across restarts.

## Glossary

- **Library**: the class in `src/lending/loans.py` that holds the catalog and the loans.
- **LoanError**: the error that the library raises for each refused action.
- **Hold**: a request by a member to get a book that is on loan, in a queue for that book.
- **Queue**: the holds for one book, in the order in which the members placed them.
- **Window**: the 3 days in which a returned book is kept for one member: the start day and the 2 days after it.
- **Kept for a member**: the state of a book that is inside the window of the first hold in its queue.
- **today**: the date that the caller passes to each action.

## Requirements

### Requirement 1: Place a hold on a book that is on loan

**User Story:** As a library member, I want to place a hold on a book that is on loan, so that I get it in my turn.

#### Acceptance Criteria

1. WHEN a member places a hold on a book that is on loan to another member, THE Library SHALL add the hold to the end of the queue for that book.
2. WHEN a member places a hold on a book that is kept for another member, THE Library SHALL add the hold to the end of the queue for that book.
3. WHEN a member places a hold, THE Library SHALL keep the number of active loans of that member the same.
4. WHEN a member who has 3 active loans places a hold on a book that is on loan, THE Library SHALL add the hold.

---

### Requirement 2: Refuse a hold that is not valid

**User Story:** As desk staff, I want invalid holds refused, so that the queue holds only real requests.

#### Acceptance Criteria

1. IF a member places a hold on a book that is on the shelf, THEN THE Library SHALL raise a `LoanError`.
2. IF a member places a hold on a book that the member has on loan, THEN THE Library SHALL raise a `LoanError`.
3. IF a member places a hold on a book for which the member already has a hold, THEN THE Library SHALL raise a `LoanError`.
4. IF a member places a hold on an unknown ISBN, THEN THE Library SHALL raise a `LoanError`.
5. IF a hold is refused, THEN THE Library SHALL leave the queue for that book as it was.

---

### Requirement 3: Keep a returned book for the first member

**User Story:** As a library member, I want a returned book kept for me when I am first in the queue, so that I get it before other members.

#### Acceptance Criteria

1. WHEN a book that has a queue is returned on day D, THE Library SHALL keep the book for the first member in the queue from day D to day D+2.
2. WHILE a book is kept for a member, THE Library SHALL let that member check it out.
3. IF a different member tries to check out a book that is kept for another member, THEN THE Library SHALL raise a `LoanError` with the message "book is held for another member".
4. WHEN the member for whom a book is kept checks it out, THE Library SHALL remove that hold from the queue.
5. IF the member for whom a book is kept has 3 active loans and checks it out, THEN THE Library SHALL raise a `LoanError` and keep the hold in the queue.
6. WHEN a book that has no queue is returned, THE Library SHALL let any member check it out.

---

### Requirement 4: Pass an uncollected book to the next member

**User Story:** As a library member, I want a book that is not collected to go to the next member in the queue, so that I get it in my turn.

#### Acceptance Criteria

1. WHEN the window of the first member ends on day E and the member has not collected the book, THE Library SHALL drop that hold.
2. WHEN a hold is dropped, THE Library SHALL keep the book for the next member in the queue from day E+1 to day E+3.
3. WHILE the book is kept for the next member, THE Library SHALL refuse checkout by any other member with a `LoanError`.
4. WHEN the window of the last member in the queue ends and that member has not collected the book, THE Library SHALL let any member check it out from the next day.

# Requirements Document

## Introduction

Members phone the desk many times a day to ask if a popular book is back, and the book goes to whoever calls at the right moment. With holds, members queue for a book that is on loan. A returned book is kept for the earliest member in the queue, and the desk reads the queue to tell members.

### Out of Scope

- Cancelling a hold
- A cap on holds per member
- Changes to reports
- Persistence of holds
- Notifications to members

## Glossary

| Term | Definition |
|------|-----------|
| **Library** | The `Library` class that keeps loans, and now holds. |
| **Member** | A person, identified by a `member_id` string. |
| **Hold** | A request by one member for one book that is on loan. |
| **Queue** | The holds on one book, in the order the members placed them. |
| **First holder** | The member whose hold is first in the queue. |
| **Kept** | The state of a returned book that only the first holder can check out. |
| **Deadline** | The last day on which the first holder can check out a kept book. |
| **Available** | A book that is not on loan and not kept. |
| **LoanError** | The error that the Library raises, with a message string. |

## Requirements

### Requirement 1: Place a Hold on a Loaned Book

**User Story:** As a member, I want to queue for a book that is on loan, so that I get it in a fair order.

#### Acceptance Criteria

1. WHEN a member places a hold on a book that is on loan, THE Library SHALL add the hold at the end of the queue for that book
2. WHEN a member with 3 active loans places a hold on a book that is on loan, THE Library SHALL accept the hold
3. WHILE a book is kept for another member, WHEN a member places a hold on that book, THE Library SHALL add the hold at the end of the queue

---

### Requirement 2: Refuse a Hold on an Available Book

**User Story:** As a desk staff member, I want holds only on loaned books, so that members check out a book on the shelf.

#### Acceptance Criteria

1. IF a member places a hold on an available book, THEN THE Library SHALL raise LoanError with the message `book is available: isbn-1`

---

### Requirement 3: Refuse a Hold on an Unknown Book

**User Story:** As a desk staff member, I want holds only on catalog books, so that the queue has no wrong entries.

#### Acceptance Criteria

1. IF a member places a hold on an ISBN that is not in the catalog, THEN THE Library SHALL raise LoanError with the message `unknown isbn: isbn-9`

---

### Requirement 4: Refuse a Second Hold on a Book

**User Story:** As a member, I want one place per member in a queue, so that no member gets ahead twice.

#### Acceptance Criteria

1. IF a member places a hold on a book on which the member already has a hold, THEN THE Library SHALL raise LoanError with the message `hold already placed: m1 isbn-1`

---

### Requirement 5: Keep a Returned Book for the First Holder

**User Story:** As a member, I want a returned book kept for me when I am first in the queue, so that I get it before later requesters.

#### Acceptance Criteria

1. WHEN a book with a queue is returned on 2026-03-10, THE Library SHALL keep the book for the first holder with the deadline 2026-03-13
2. WHEN the first holder checks out the kept book on or before the deadline, THE Library SHALL create the loan and remove the hold from the queue
3. WHEN a book with no queue is returned, THE Library SHALL make the book available to any member

---

### Requirement 6: Refuse Checkout of a Kept Book

**User Story:** As a member who is first in the queue, I want other members kept off my book, so that my place in the queue counts.

#### Acceptance Criteria

1. IF a member who is not the first holder checks out a kept book, THEN THE Library SHALL raise LoanError with the message `book is kept for another member: isbn-1`

---

### Requirement 7: Pass an Uncollected Book to the Next Holder

**User Story:** As a member who is next in the queue, I want the book passed on when the first holder does not collect it, so that the book does not wait on the shelf.

#### Acceptance Criteria

1. WHEN the first holder does not check out the kept book by the deadline 2026-03-13, THE Library SHALL remove that hold and keep the book for the next holder with the deadline 2026-03-17
2. IF the removed holder checks out the book on 2026-03-14 while the next holder has it kept, THEN THE Library SHALL raise LoanError with the message `book is kept for another member: isbn-1`
3. WHEN the last holder in the queue does not check out the kept book by the deadline, THE Library SHALL make the book available to any member

---

### Requirement 8: Apply the Loan Limit to Holds

**User Story:** As a desk staff member, I want holds kept apart from the 3-loan limit, so that the limit still counts only books in hand.

#### Acceptance Criteria

1. IF the first holder has 3 active loans and checks out the kept book, THEN THE Library SHALL raise LoanError with the message `loan limit reached: m1` and keep the hold
2. WHEN a member with 2 active loans and one or more holds checks out an available book, THE Library SHALL create the loan

---

### Requirement 9: Show the Queue of a Book

**User Story:** As a desk staff member, I want to read the queue of a book, so that I can tell the right member that the book is back.

#### Acceptance Criteria

1. WHEN the desk looks up the holds on a book, THE Library SHALL return the member IDs in queue order
2. WHILE a book is kept, WHEN the desk looks up the holds on the book, THE Library SHALL show the first holder and the deadline
3. IF the desk looks up the holds on an ISBN that is not in the catalog, THEN THE Library SHALL raise LoanError with the message `unknown isbn: isbn-9`

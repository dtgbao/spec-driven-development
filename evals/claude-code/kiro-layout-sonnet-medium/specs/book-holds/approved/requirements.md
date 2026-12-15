# Requirements Document

## Introduction

Members phone the desk about 15 times a day to ask if a popular book is back, and the next copy goes to whoever calls at the right moment. With holds, members join a queue for a book on loan. A returned book waits 3 days for the first member in the queue, then passes to the next member.

### Out of scope

- Cancelling a hold, and a hold that expires before the book comes back.
- A cap on holds per member or per book.
- Hold figures in the end-of-day report.
- Notifications to members. The desk tells them.
- Persistence of holds after a restart.
- Fees for holds.

## Glossary

| Term | Definition |
|------|-----------|
| **Library** | The `Library` class. It records loans and holds for one branch. |
| **Member** | A borrower, known by a `member_id` string. |
| **Desk** | The branch staff who look up the hold queue and tell members. |
| **Hold** | A request by one member to borrow one book next. |
| **Hold queue** | The holds on one book, in the order that members placed them. The first hold is the front. |
| **Return day** | The `today` date that the caller passes when the book is returned. |
| **Reservation** | The 3 days when only the member at the front can check out the book. |
| **Available** | Not on loan and not under a reservation. |
| **Refuse** | Raise `LoanError` with the given message and change no loan or hold. |

## Requirements

### Requirement 1: Place a Hold on a Book

**User Story:** As a member, I want to join the queue for a book that I cannot borrow now, so that I get it in a fair order.

#### Acceptance Criteria

1. WHEN a member places a hold on a book that is on loan, THE Library SHALL add the hold to the end of the hold queue of that book.
2. WHEN a member places a hold on a book under a reservation for another member, THE Library SHALL add the hold to the end of the hold queue.
3. WHEN two members place holds on the same book, THE Library SHALL keep the hold that was placed first nearer the front.
4. WHEN a member places a hold on a book that the same member has on loan, THE Library SHALL add the hold to the end of the hold queue.

---

### Requirement 2: Refuse a Hold on an Available Book

**User Story:** As a desk staff member, I want a hold on an available book refused, so that the member checks it out instead.

#### Acceptance Criteria

1. IF a member places a hold on an available book, THEN THE Library SHALL refuse with the message `book is available: <isbn>`.

---

### Requirement 3: Refuse a Hold on an Unknown Book

**User Story:** As a desk staff member, I want a hold on an unknown ISBN refused, so that no queue exists for a book that the branch does not have.

#### Acceptance Criteria

1. IF a member places a hold on an ISBN that is not in the catalog, THEN THE Library SHALL refuse with the message `unknown isbn: <isbn>`.

---

### Requirement 4: Refuse a Second Hold on One Book

**User Story:** As a member, I want each member to have one place in a queue, so that no member gets a book twice in turn.

#### Acceptance Criteria

1. IF a member places a hold on a book on which that member already has a hold, THEN THE Library SHALL refuse with the message `hold already placed: <member_id> <isbn>`.
2. WHEN a member who collected a held book places a new hold on that book, THE Library SHALL add the hold to the end of the hold queue.

---

### Requirement 5: Holds Do Not Count Toward the Loan Limit

**User Story:** As a member, I want my holds kept apart from my loans, so that a hold does not stop me from borrowing.

#### Acceptance Criteria

1. WHEN a member with 3 active loans places a hold on a book on loan, THE Library SHALL add the hold to the hold queue.
2. WHEN a member with 2 active loans and 1 or more holds checks out an available book, THE Library SHALL create the loan.

---

### Requirement 6: Reserve a Returned Book for the Front

**User Story:** As a member at the front of a queue, I want the returned book kept for me, so that I can collect it before others.

#### Acceptance Criteria

1. WHEN a book with 1 or more holds is returned, THE Library SHALL reserve it for the member at the front on the return day and the 2 days after it.
2. WHEN a book with no holds is returned, THE Library SHALL make the book available on the return day.

---

### Requirement 7: Refuse Checkout of a Book Reserved for Another

**User Story:** As a member at the front of a queue, I want other members kept from my reserved book, so that the queue order holds.

#### Acceptance Criteria

1. IF a member checks out a book under a reservation for another member, THEN THE Library SHALL refuse with the message `book is held for another member: <isbn>`.

---

### Requirement 8: Collect a Reserved Book

**User Story:** As a member at the front of a queue, I want to check out my reserved book, so that I can read it.

#### Acceptance Criteria

1. WHEN the member at the front checks out the book during the reservation, THE Library SHALL create the loan.
2. WHEN the member at the front checks out the book during the reservation, THE Library SHALL remove the hold of that member from the hold queue.
3. IF the member at the front has 3 active loans, THEN THE Library SHALL refuse with the message `loan limit reached: <member_id>`.
4. WHEN the member at the front is refused at the loan limit, THE Library SHALL keep the reservation to its last day.

---

### Requirement 9: Pass an Uncollected Book to the Next Member

**User Story:** As the next member in a queue, I want an uncollected book passed to me, so that one member cannot block the queue.

#### Acceptance Criteria

1. WHEN the reservation ends with no checkout, THE Library SHALL remove the hold of the member at the front from the hold queue.
2. WHEN a reservation ends with no checkout and another hold is in the queue, THE Library SHALL reserve the book for the next member on the 3 days after the last reservation day.
3. WHEN a reservation ends with no checkout and no other hold is in the queue, THE Library SHALL make the book available on the day after the reservation.

---

### Requirement 10: Look Up the Hold Queue

**User Story:** As a desk staff member, I want to see the hold queue of a book, so that I can tell the next member that the book is ready.

#### Acceptance Criteria

1. WHEN the desk looks up the hold queue of a book on a given day, THE Library SHALL return the `member_id` of each hold, front first.
2. WHILE the book is under a reservation on that day, THE Library SHALL return the last day on which the member at the front can collect it.
3. WHEN the desk looks up a book with no holds, THE Library SHALL return an empty queue.
4. IF the desk looks up an ISBN that is not in the catalog, THEN THE Library SHALL refuse with the message `unknown isbn: <isbn>`.

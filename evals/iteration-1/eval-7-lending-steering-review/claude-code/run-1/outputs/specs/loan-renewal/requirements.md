# Requirements Document

## Introduction

Members phone the desk to ask for more time. Staff now return the book and check it out again, which resets the loan limit count. The library will let a loan be renewed once, by loan id, and the due date moves 14 days later than the old due date.

### Limits

- The caller checks who asks. `renew` does not check the member.
- `renew` reads no date. An overdue loan renews like any active loan.
- Out of scope: holds, waiting members, and keeping a fee already owed at renewal.

## Glossary

| Term | Definition |
|------|-----------|
| **Renewal** | A change of the due date of an active loan to 14 days after its old due date. |
| **Active loan** | A loan that has not been returned. |

## Requirements

### Requirement 1: Renew an Active Loan

**User Story:** As a desk member of staff, I want to renew an active loan, so that a member keeps the book without a return and a new checkout.

#### Acceptance Criteria

1. WHEN an active loan with no renewal is renewed, THE library SHALL set its due date to 14 days after the old due date
2. WHEN a renewal succeeds, THE library SHALL return the renewed loan

---

### Requirement 2: Refuse a Second Renewal

**User Story:** As a desk member of staff, I want a loan to renew only once, so that a member cannot keep a book without limit.

#### Acceptance Criteria

1. IF a loan has been renewed once, THEN THE library SHALL raise `LoanError` with the message `renewal limit reached: <loan id>`

---

### Requirement 3: Refuse a Returned Loan

**User Story:** As a desk member of staff, I want a renewal of a returned loan to fail, so that a closed loan cannot change.

#### Acceptance Criteria

1. IF a loan has been returned, THEN THE library SHALL raise `LoanError` with the message `loan already returned: <loan id>`

---

### Requirement 4: Refuse an Unknown Loan

**User Story:** As a desk member of staff, I want a renewal of a wrong loan id to fail with a clear error, so that I can find the mistake.

#### Acceptance Criteria

1. IF no loan has the given id, THEN THE library SHALL raise `LoanError` with the message `unknown loan: <loan id>`

---

### Requirement 5: Charge the Fee from the New Due Date

**User Story:** As a desk member of staff, I want the late fee to follow the due date, so that a renewed loan is charged by the same rule as any other loan.

#### Acceptance Criteria

1. WHEN a renewed loan is returned, THE library SHALL compute its fee from the new due date
2. WHEN a loan with no renewal is returned, THE library SHALL compute its fee from the original due date

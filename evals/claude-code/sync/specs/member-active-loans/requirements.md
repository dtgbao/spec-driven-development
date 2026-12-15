# Requirements Document

## Introduction

The desk clerk gets a new `Library` method that lists the active loans of one member, sorted by due date. The clerk does not have to scroll through all loans anymore.

**Outcome:** `Library` can list the active loans of one member, sorted by due date.
**User:** The desk clerk, when members ask which books they have and when they are due.
**Why now:** The clerk now scrolls through all loans to answer.
**Success:** For a member id, a test gets a `list[Loan]` of only that member's loans with `returned is None`, ordered by due date and then by loan id from highest to lowest. A member with no active loans, or an unknown id, gets an empty list and no `LoanError`.
**Constraint:** Returns `Loan` objects, with no book title (the clerk knows the titles from the isbn). The caller passes no date and no clock is read.
**Out of scope:** Changing `checkout` or `report.on_loan` to share the new rule, overdue flags, a CLI or HTTP layer, and member validation.

## Glossary

- **Library**: the class `lending.Library`. It holds all loans of the branch.
- **Loan**: the dataclass `lending.Loan`, with the fields `id`, `member_id`, `isbn`, `start`, `due`, `returned` and `fee`.
- **Member id**: the `member_id` string on a loan. There is no member class or registry.
- **Active loan**: a loan with `returned` equal to `None`.
- **Loan id**: the `id` field of a loan. `Library` gives the ids in checkout order, from 1.
- **Due date**: the `due` field of a loan. It is the checkout date plus 14 days.

## Requirements

### Requirement 1: See only the active loans of one member

**User Story:** As a desk clerk, I want to get the active loans of the member at the desk, so that I can tell the member which books they have.

#### Acceptance Criteria

1.1 WHEN the clerk asks for the active loans of a member id, THE Library SHALL return a `list[Loan]` that holds each active loan of that member.

1.2 WHEN the clerk asks for the active loans of member `m1` and member `m2` has active loans, THE Library SHALL leave out each loan of `m2`.

1.3 WHEN the clerk asks for the active loans of a member who returned a loan, THE Library SHALL leave out the returned loan.

### Requirement 2: See the loans in due date order

**User Story:** As a desk clerk, I want the loans of the member ordered by due date, so that I can tell the member first which book is due first.

#### Acceptance Criteria

2.1 WHEN the active loans of the member have different due dates, THE Library SHALL put the loan with the earlier due date first.

2.2 WHEN two active loans of the member have the same due date, THE Library SHALL put the loan with the higher loan id first.

### Requirement 3: Get an empty list for a member with no active loan

**User Story:** As a desk clerk, I want an empty list when the member has no active loan, so that I can tell the member that they have no book, with no error at the desk.

#### Acceptance Criteria

3.1 IF each loan of the member is returned, THEN THE Library SHALL return an empty list.

3.2 IF the member id is on no loan in the Library, THEN THE Library SHALL return an empty list and raise no `LoanError`.

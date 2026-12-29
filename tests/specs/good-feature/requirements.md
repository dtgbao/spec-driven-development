# Requirements Document

## Introduction

The desk gets 20 renewal calls each day from members who want to keep a book longer. This feature lets a member renew an active loan one time, for 14 days.

### Success Criteria

- **Flow:** A member renews an active loan at the desk and gets the new due date
- **Typical input:** One loan of 14 days, on or before its due date

## Out of Scope

- A renewal of a late loan.
- A renewal by the member at home.

## Glossary

| Term | Definition |
|------|-----------|
| **Renewal** | a change of the due date of an active loan to 14 days later. |

## Requirements

### Requirement 1: Renew an active loan

**User Story:** As a member, I want to renew my loan, so that I can finish the book.

#### Acceptance Criteria

1. WHEN a member renews an active loan on or before its due date, THE Library SHALL set the due date to 14 days after the old due date
2. IF the loan has one renewal, THEN THE Library SHALL refuse the renewal with the message "renewal limit reached"
3. IF the Library refuses a second renewal, THEN THE Library SHALL keep the due date unchanged

---

### Requirement 2: Keep the late fee correct

**User Story:** As a desk clerk, I want the fee to use the new due date, so that the cash drawer agrees with the report.

#### Acceptance Criteria

1. WHEN a member returns a renewed loan, THE Library SHALL calculate the late fee from the new due date

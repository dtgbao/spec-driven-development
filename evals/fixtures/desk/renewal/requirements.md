# Requirements Document

## Introduction

The staff renew an active loan one time, so that they do not return a book and lend it again.

## Glossary

| Term | Definition |
|------|-----------|
| **Renewal** | a change of the due date of an active loan to 14 days later. |

## Requirements

### Requirement 1: Renew an active loan

**User Story:** As a desk clerk, I want to renew a loan, so that the day report counts only real returns.

#### Acceptance Criteria

1. WHEN the staff renew an active loan, THE Desk SHALL set the due date to 14 days after the old due date
2. IF the loan has one renewal, THEN THE Desk SHALL refuse the renewal with the message "renewal limit reached: 1" for loan 1
3. IF the Desk refuses a second renewal, THEN THE Desk SHALL keep the due date unchanged

---

### Requirement 2: Renew only an active loan

**User Story:** As a desk clerk, I want an error for a returned loan, so that I see that I typed the wrong number.

#### Acceptance Criteria

1. IF the loan is returned, THEN THE Desk SHALL refuse the renewal with the message "loan already returned: 1" for loan 1
2. IF the Desk refuses the renewal of a returned loan, THEN THE Desk SHALL keep the due date unchanged

---

### Requirement 3: Keep the late fee correct

**User Story:** As a desk clerk, I want the fee to use the new due date, so that a member pays only for real late days.

#### Acceptance Criteria

1. WHEN the staff take back a renewed loan, THE Desk SHALL calculate the late fee from the new due date

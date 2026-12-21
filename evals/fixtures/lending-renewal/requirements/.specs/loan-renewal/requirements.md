# Requirements Document

## Introduction

Members phone the desk for more time on a book, and staff must return the book and check it out again (issue #42). Staff get a renew action that adds 14 days to the due date of a loan. Each loan can be renewed one time, and only while it is not late.

### Constraints

- The caller passes `today`. No code reads a clock.
- Python standard library only.
- The existing rules stay: 3 active loans per member, the minimum late fee of one day, and the end-of-day report.

### Out of scope

- A cap other than one renewal per loan.
- Holds or reservations.
- Renewal figures in the end-of-day report.
- Charging or forgiving a late fee at renewal.
- A check of who asks for the renewal.

## Glossary

| Term | Definition |
|------|-----------|
| **Library** | The class that holds all loans and does checkout, return and renew. |
| **Loan** | One checkout of one book by one member, with a `due` date. |
| **Active loan** | A loan with no `returned` date. |
| **Late loan** | An active loan where `today` is after `due`. |
| **Renew** | The action that moves `due` of an active loan 14 days later. |
| **LoanError** | The error that the Library raises for a refused action, with the message "<reason>: <id>". |
| **Late fee** | The fee that the Library computes at return from `due` and the return date. |

## Requirements

### Requirement 1: Renew an Active Loan

**User Story:** As desk staff, I want to renew a loan on a call, so that the member keeps the book without a return and a new checkout.

#### Acceptance Criteria

1. WHEN staff renew an active loan with due 2026-03-15 on 2026-03-10, THE Library SHALL set `due` to 2026-03-29
2. WHEN staff renew an active loan with due 2026-03-15 on 2026-03-15, THE Library SHALL set `due` to 2026-03-29
3. WHEN staff renew a loan, THE Library SHALL keep the loan active, with no `returned` date
4. WHEN staff renew a loan of a member who holds 3 active loans, THE Library SHALL renew the loan

---

### Requirement 2: Reject a Second Renewal

**User Story:** As a library, I want one renewal per loan, so that one member cannot hold a popular title forever.

#### Acceptance Criteria

1. IF staff renew an active loan that was renewed before, THEN THE Library SHALL raise `LoanError` with the message "loan already renewed: <id>"
2. IF staff renew an active loan that was renewed before, THEN THE Library SHALL keep `due` unchanged
3. IF staff renew a renewed active loan with due 2026-03-29 on 2026-03-30, THEN THE Library SHALL raise `LoanError` with the message "loan already renewed: <id>"

---

### Requirement 3: Reject Renewal of a Late Loan

**User Story:** As desk staff, I want a late loan to be refused, so that the member returns the book and pays the fee.

#### Acceptance Criteria

1. IF staff renew an active loan that was not renewed, with due 2026-03-15, on 2026-03-16, THEN THE Library SHALL raise `LoanError` with the message "loan is late: <id>"
2. IF staff renew a late loan, THEN THE Library SHALL keep `due` unchanged
3. WHEN a member returns a loan with due 2026-03-15 on 2026-03-18 after a refused renewal, THE Library SHALL charge a late fee of 0.75

---

### Requirement 4: Reject Renewal of an Unknown Loan

**User Story:** As desk staff, I want a wrong loan id to be refused, so that I do not change a loan by mistake.

#### Acceptance Criteria

1. IF staff renew a loan id that the Library does not hold, THEN THE Library SHALL raise `LoanError` with the message "unknown loan: <id>"

---

### Requirement 5: Reject Renewal of a Returned Loan

**User Story:** As desk staff, I want a returned loan to be refused, so that its record and fee stay correct.

#### Acceptance Criteria

1. IF staff renew a returned loan, renewed or not, THEN THE Library SHALL raise `LoanError` with the message "loan already returned: <id>"
2. IF staff renew a returned loan, THEN THE Library SHALL keep `due`, `returned` and `fee` unchanged

---

### Requirement 6: Charge the Late Fee From New Due

**User Story:** As a member, I want the renewed due date to apply at return, so that the fee counts from the new due date.

#### Acceptance Criteria

1. WHEN a member returns a renewed loan with due 2026-03-29 on 2026-03-28, THE Library SHALL charge a late fee of 0.00
2. WHEN a member returns a renewed loan with due 2026-03-29 on 2026-03-29, THE Library SHALL charge a late fee of 0.25
3. WHEN a member returns a renewed loan with due 2026-03-29 on 2026-03-30, THE Library SHALL charge a late fee of 0.25

# Requirements Document

## Introduction

A deploy last week lost 14 emails of invoices, and nobody saw it. This feature sends each email also after a restart or a failure of the mail server. It also sends one reminder for an invoice that is not paid.

### Success Criteria

- **Flow:** An invoice email reaches the customer after a restart of the app
- **Flow:** A customer with an open invoice gets one reminder
- **Typical input:** One invoice with one customer address

## Out of Scope

- The payment itself.
- A change of the email text.
- A page that shows the emails.

## Glossary

| Term | Definition |
|------|-----------|
| **Email state** | the state of the email of an invoice: `waiting`, `sent` or `failed`. |
| **Reminder** | the one email that asks for the payment of an invoice that is not paid. |

## Requirements

### Requirement 1: Send Each Invoice

**User Story:** As the owner of the shop, I want each invoice to reach its customer, so that the customer pays it.

#### Acceptance Criteria

1. WHEN a client creates an invoice, THE Invoice Service SHALL answer 201 with the email state `waiting` before it sends the email
2. WHEN the mail server accepts the email, THE Invoice Service SHALL set the email state to `sent`
3. WHEN the service starts again after a stop, THE Invoice Service SHALL send each email that has the state `waiting`

---

### Requirement 2: Try a Failed Email Again

**User Story:** As the owner of the shop, I want a failed email to be tried again, so that a short failure of the mail server loses nothing.

#### Acceptance Criteria

1. IF the mail server refuses an email for the first, second, third or fourth time, THEN THE Invoice Service SHALL try the email again after a wait
2. IF the mail server refuses an email for the fifth time, THEN THE Invoice Service SHALL set the email state to `failed`

---

### Requirement 3: Remind the Customer

**User Story:** As the owner of the shop, I want a reminder for an invoice that is not paid, so that I do not have to look for it.

#### Acceptance Criteria

1. WHEN the time is 08:00 UTC, THE Invoice Service SHALL send a reminder for each invoice that is not paid 14 days after its creation
2. IF an invoice has a reminder, THEN THE Invoice Service SHALL send no second reminder for it

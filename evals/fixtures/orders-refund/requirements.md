# Requirements Document

## Introduction

The staff makes about 30 refunds a day by hand at the page of the payment provider. This feature gives the money of a paid order back with one request to the order service. It also works if the payment provider is down for some time.

### Success Criteria

- **Flow:** A staff member asks for a refund, and the customer gets the money with no work by hand
- **Typical input:** One paid order of 20 to 200 EUR

## Out of Scope

- A refund of a part of the price.
- An email about the refund.
- The staff page and its login.

## Glossary

| Term | Definition |
|------|-----------|
| **Refund** | the full price of one paid order that goes back to the customer. |
| **Refund state** | the state of a refund: `waiting`, `done` or `failed`. |
| **Payment Provider** | the outside company that moves the money. |

## Requirements

### Requirement 1: Ask for a Refund

**User Story:** As a staff member, I want to ask for a refund with one request, so that I do not open the page of the provider.

#### Acceptance Criteria

1. WHEN a staff member asks for the refund of a paid order, THE Order Service SHALL answer 202 with the refund state `waiting` before it calls the Payment Provider
2. IF the order is not paid, THEN THE Order Service SHALL answer 409 and make no refund
3. IF the payment is older than 90 days, THEN THE Order Service SHALL answer 409 and make no refund
4. IF the order has a refund with the state `waiting` or `done`, THEN THE Order Service SHALL answer 409 and make no second refund
5. WHEN a staff member reads an order with a refund, THE Order Service SHALL show the refund state

---

### Requirement 2: Give the Money Back

**User Story:** As a staff member, I want the service to finish the refund, so that a short failure of the provider gives me no work.

#### Acceptance Criteria

1. WHEN the Payment Provider accepts the refund, THE Order Service SHALL set the refund state to `done`
2. IF the Payment Provider gives no answer or a server error for the first, second, third or fourth time, THEN THE Order Service SHALL try the refund again after a wait
3. IF the Payment Provider gives no answer or a server error for the fifth time, THEN THE Order Service SHALL set the refund state to `failed`
4. IF the Payment Provider refuses the refund, THEN THE Order Service SHALL set the refund state to `failed` with no new attempt
5. IF the service calls the Payment Provider again for the same refund, THEN THE Order Service SHALL move the money only one time

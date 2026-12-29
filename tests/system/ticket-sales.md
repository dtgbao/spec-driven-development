# System Design: Ticket Sales

**Status:** Approved · **Date:** 2026-12-29

A website sells numbered seats for concerts. Most buyers come in the first minutes of a sale.

## Load and Limits

| Fact | Value | Source |
|---|---|---|
| First version | A buyer holds seats, pays, and gets the ticket by email. The staff makes an event with its seat map | The user |
| Not in the first version | Resale of tickets, a mobile app | The user |
| Sales | 4 each month, 8,000 seats each | The user |
| Buyers in a sale | 40,000 in 10 minutes | The user |
| Seat holds at the peak | 1,000 each second | 40,000 buyers × 3 tries / 600 s = 200, × 5 for the first minute (assumption) |
| Views of the seat map at the peak | 8,000 each second | 40,000 buyers × 1 view / 5 s, if all buyers wait at the same time (assumption) |
| All requests at the peak | 9,000 each second | 1,000 + 8,000, without the page files and the payments |
| Views of the seat map | 19.2 million each month | 40,000 buyers × 120 views (one each 5 s) × 4 sales |
| Response time of a hold | 500 ms for 95% of the requests | The user |
| Time to pay | 10 minutes after the hold | Assumption |
| A seat with two owners | Never | The user |
| A paid order that is lost | Never | The user |

### Limits

| Limit | Value | Source | Kept by |
|---|---|---|---|
| Down time | 30 minutes each month, not in a sale | The user | A database in two zones, and 2 or more API containers. The user accepts 2 minutes if a zone fails in a sale |
| Cost | 800 USD each month, without the payment fees | The user | The total is 681.75 with the peak |
| Services | Stripe for the payments | The user | Stripe is the payment provider |
| Team | 3 developers, TypeScript and Postgres. Nobody operates servers | The user | Containers and a database that AWS operates |

## Overview

```mermaid
flowchart LR
  B[Browser] --> C[CDN]
  C -->|pages, seat map| A[API]
  B -->|card data| P[Payment provider]
  A --> D[(Database)]
  P -->|payment event| A
  D --> W[Worker]
  W --> M[Email service]
  W -->|refund, close page| P
```

| Part | Does | Owns |
|---|---|---|
| CDN | Gives the pages. Keeps the seat map for 2 seconds | — |
| API | Holds seats, starts payments, takes payment events | — |
| Database | Keeps the state | Events, seats, orders, jobs |
| Worker | Reads the job table each second (assumption). Sends the tickets and the refunds, and closes the payment pages | — |
| Payment provider | Takes the card data and the money | Cards, payments |
| Email service | Sends the emails | — |

## Technologies

| Part | Technology | Reason |
|---|---|---|
| CDN | Amazon CloudFront, Business plan | 19.2 million views are more than the 10 million requests of the Pro plan |
| API, Worker | Node.js in containers on AWS Fargate | The team knows TypeScript, and nobody operates servers |
| Database | Amazon RDS for PostgreSQL, in two zones | No paid order is lost if one zone fails |
| Jobs | A table in the database | 32,000 tickets each month need no broker |
| Payment provider | Stripe | The team uses it today |
| Email service | Amazon SES | It is in the same cloud account |
| Cloud resources | Terraform | The team wants the resources in files |
| CI/CD | GitHub Actions | The repository is on GitHub |
| Load test | k6 | The team writes the tests in JavaScript |

### Limits of Outside Services

| Service | Limit | What the system does |
|---|---|---|
| Stripe | A payment page stays open for [30 minutes or more](https://docs.stripe.com/payments/checkout/managing-limited-inventory) | The worker closes it when the hold ends |
| Stripe | It sends an event again for [up to 3 days](https://docs.stripe.com/webhooks) | The API knows the event ID |
| Amazon RDS | A change of the zone takes [60 to 120 seconds](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.Failover.html) | The page shows "try again" |

## Flows

### Hold seats and pay

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant D as Database
  participant P as Payment provider
  B->>A: hold seats
  A->>D: hold each free seat, all or none
  A-->>B: held until 10 minutes from now
  B->>A: start payment
  A->>P: create payment page for the order
  A->>D: job "close page" at the end of the hold
  B->>P: card data
  P->>A: payment event
  A->>D: seats sold, order paid, job "send ticket"
```

| Failure | Result |
|---|---|
| Another buyer has one of the seats | The buyer gets no seat and sees the present map |
| The buyer closes the page | The hold ends after 10 minutes. The next hold takes the seat. The worker closes the payment page |
| The payment comes after the end of the hold, before the page closes | If nobody took the seat, the order is paid. If not, the worker sends the money back |
| The API stops before it saves a payment event | The provider sends the event again |
| The database changes the zone | Holds fail for 1 to 2 minutes. The page shows "try again" |

### Send a ticket

```mermaid
sequenceDiagram
  participant W as Worker
  participant D as Database
  participant M as Email service
  W->>D: take a job, with a lock
  W->>M: send the ticket
  W->>D: job done
```

| Failure | Result |
|---|---|
| The email service does not answer | The worker tries again for 24 hours. The ticket is also on the order page |
| The worker stops after the send | The buyer gets the same ticket two times. This is permitted |

### Contracts

| Contract | From → to | Data | Second delivery |
|---|---|---|---|
| `POST /holds` | Browser → API | Event, seats, buyer | The API sees that the buyer has the seat, and gives the same hold |
| `payment event` | Payment provider → API | Event ID, order, amount, state | The API knows the event ID and does nothing |
| Job `send-ticket` | API → Worker | Order | The buyer gets the ticket again |
| Job `close-page` | API → Worker | Order, time | The page is closed already, so nothing occurs |
| Job `refund` | API → Worker | Payment, amount | The payment provider knows the key of the refund and does nothing |

## Riskiest Mechanism

A seat never has two owners, also when 1,000 buyers try at the same time. One statement in the database decides. The API keeps no state.

```sql
INSERT INTO seats (event_id, seat_id, buyer_id, held_until)
VALUES ($1, $2, $3, now() + interval '10 minutes')
ON CONFLICT (event_id, seat_id) DO UPDATE
  SET buyer_id = excluded.buyer_id, held_until = excluded.held_until
  WHERE seats.order_id IS NULL AND seats.held_until < now()
RETURNING buyer_id;
```

The primary key is `(event_id, seat_id)`. A buyer has the seat only if the statement gives a row. The API sorts the seats of a hold by ID, so two holds do not lock each other.

**Test:** 200 clients hold one free seat at the same time → one client gets a row. The same test after the end of the hold → one client gets a row. Spec 1 has it.

**Load test:** 1,000 holds each second for 60 seconds → 95% in less than 500 ms, and no seat with two owners. Spec 2 has it.

## Resources and Cost

Prices of 2026-12-29, in USD for each month of 730 hours, for the region us-east-1.

| Resource | Calculation | Expected | Peak adds | Price |
|---|---|---|---|---|
| CDN, Business plan | Flat, 125 million requests | 200.00 | 0.00 | [CloudFront](https://aws.amazon.com/cloudfront/pricing/) |
| API, 2 containers of 1 vCPU (ARM) and 2 GB | 2 × 730 h × (0.03238 + 2 × 0.00356) | 57.67 | 8 more × 8 h = 2.53 | [Fargate](https://aws.amazon.com/fargate/pricing/) |
| Worker, 1 container of 0.5 vCPU and 1 GB | 730 h × (0.01619 + 0.00356) | 14.42 | 0.00 | [Fargate](https://aws.amazon.com/fargate/pricing/) |
| Database, db.m7g.large in two zones | 730 h × 0.337 | 246.01 | 0.00 | [RDS for PostgreSQL](https://aws.amazon.com/rds/postgresql/pricing/) |
| Storage, 100 GB gp3 in two zones | 100 × 0.23 | 23.00 | 0.00 | [RDS for PostgreSQL](https://aws.amazon.com/rds/postgresql/pricing/) |
| Load balancer | 730 h × (0.0225 + 1 unit × 0.008) | 22.27 | 40 units × 8 h = 2.56 | [Elastic Load Balancing](https://aws.amazon.com/elasticloadbalancing/pricing/) |
| Public addresses of the 3 containers | 3 × 730 h × 0.005 | 10.95 | 8 more × 8 h = 0.32 | [VPC](https://aws.amazon.com/vpc/pricing/) |
| Email, 32,000 tickets | 32,000 × 0.0001 | 3.20 | 0.00 | [SES](https://aws.amazon.com/ses/pricing/) |
| Test environment: 1 container for the API and the worker, db.t4g.medium in one zone, 20 GB, load balancer, 1 address | 14.42 + 730 h × 0.065 + 20 × 0.115 + 22.27 + 3.65 | 90.09 | 0.00 | The same pages |
| Load test: the size of production and 1 container for k6, one time each month (assumption) | 8 h × (0.337 + 11 × (0.03238 + 2 × 0.00356) + 40 units × 0.008) | 8.73 | 0.00 | The same pages |
| **Total** | Limit: 800 | **676.34** | **5.41** | |

The peak is 4 sales of 2 hours. It needs 10 API containers: 1,000 holds each second / 100 for each container (assumption). The load test measures this. The database is the largest cost. Its size must carry the load test of spec 2.

## Setup

1. An owner of the team opens the AWS account and sets a cost alarm at 700 USD.
2. The owner of the domain points its DNS at the CDN.
3. An owner of the team makes the Stripe keys and puts them into AWS Secrets Manager.
4. An owner of the team lets GitHub Actions use the AWS account through OpenID Connect. No AWS key is in GitHub.
5. Amazon SES needs a request to send to each address. The request can take a day (not checked).

## Deployment

- **Environments:** a local one in Docker, a test environment and production. The test environment has the smallest sizes.
- **A change:** a pull request runs the tests and `terraform plan`. A merge goes to the test environment. **The user starts** the step to production.
- **A change of the resources:** **the user starts** `terraform apply` after they read the plan. It can create resources that cost money.
- **Load test:** **the user starts** it, because it costs money. The test environment has the size of production for 8 hours.
- **A change of the database:** the new code works with the old and the new schema. The removal of a column is a later change.
- **Way back:** deploy the container image of the last version.
- **Before a sale:** **the user starts** the change from 2 to 10 API containers, 30 minutes before.
- **Monitoring:** the response time and the errors of `POST /holds`, the CPU of the database, and the age of the oldest job. An alarm goes to the phone of the team.

## Specs

| # | Spec | Result | Needs |
|---|---|---|---|
| 1 | `hold-one-seat` | The CI/CD and the resource files exist. A buyer can hold one seat on the test environment, through all parts up to the database. The test of the riskiest mechanism passes | — |
| 2 | `sale-load-test` | The load test runs against the test environment with the size of production. It shows if the database is large enough | 1 |
| 3 | `pay-for-seats` | A buyer holds several seats and pays. The payment page closes with the hold, and a late payment gets its money back | 1 |
| 4 | `send-tickets` | The buyer gets the ticket by email and on the order page | 3 |
| 5 | `manage-events` | The staff makes an event with its seat map | 1 |

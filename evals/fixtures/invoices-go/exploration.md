# Exploration: invoice-email

**Test command:** none
**Stack:** Go 1.25 with net/http, PostgreSQL 17 with pgx 5.7.6, a handmade queue in memory
**Standards:** none
**ADRs:** none

## How it works today
- `POST /invoices` stores the invoice, then puts one email into the queue. `internal/invoice/handler.go:33`
- The queue is a channel in memory with space for 100 jobs. `internal/queue/queue.go:14`
- One goroutine runs each job one time. An error goes only to the log. `internal/queue/queue.go:33`
- One server runs one copy of the service, and a deploy stops it. `README.md:7`

## Why it is so
- unknown

## What the change can touch
- The queue `internal/queue/queue.go:13`
- The handler of a new invoice `internal/invoice/handler.go:21`
- The table of the invoices `schema.sql:1`

## Signs
- Handmade queue: the request needs a retry, and a job runs only one time `internal/queue/queue.go:33`
- Handmade queue: the request needs jobs that survive a restart, and the jobs are in memory `internal/queue/queue.go:14`
- Handmade queue: the request needs a schedule, and the queue has none `internal/queue/queue.go:27`
- Handmade queue, used by: the handler of a new invoice `internal/invoice/handler.go:33` (the change touches it). There is no other caller

## Not answered by the code
- How often an email is tried again.

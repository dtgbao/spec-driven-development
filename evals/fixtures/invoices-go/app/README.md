# Invoices

The service stores the invoices of a small shop and sends each one to the customer by email.

- `main.go` starts the HTTP server on port 8080 and one worker.
- `DATABASE_URL` names the PostgreSQL 17 database. `schema.sql` has its table.
- One virtual server runs one copy of the service. A deploy stops it and starts it again.

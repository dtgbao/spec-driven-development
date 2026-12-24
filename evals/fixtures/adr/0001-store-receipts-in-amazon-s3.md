# ADR-0001: Store receipts in Amazon S3 only

## Status

Accepted

## Date

2026-05-25

## Context

Staff send their receipts by email, and the files stay in an inbox. The contract of the present customer names Amazon S3.

## Decision

The upload code calls the S3 client directly. The app has one customer, so one provider is sufficient.

## Alternatives Considered

### An interface for more than one provider

- Pros: another provider needs no change of the upload code.
- Cons: one more layer for one provider.
- Rejected: no customer needs another provider.

## Consequences

- The upload code stays small.
- A customer with another cloud needs a change of the upload code.

## Sources

- `src/cloudsdk/s3.py`: the client

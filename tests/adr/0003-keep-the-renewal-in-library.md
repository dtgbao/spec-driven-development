# ADR-0003: Keep the renewal in Library

## Status

Accepted

## Date

2026-03-02

## Context

Members ask for more time, and the desk must return the book and check it out again. A renewal changes the due date, and the late fee reads that date.

## Decision

`Library.renew` moves the due date and counts the renewal on the loan. `Library` stays the only writer of a loan.

## Alternatives Considered

### A Renewals module

- Pros: the rules of a renewal are in one small module.
- Cons: `Library` and `Renewals` both write the due date.
- Rejected: two modules own the due date.

## Consequences

- The late fee needs no change, because it reads the same due date.
- `Library` gets one more public method and one more reason to change.

## Sources

- `.specs/loan-renewal/design.md`: Alternatives Considered
- `src/lending/loans.py`: `Library` and `late_fee`

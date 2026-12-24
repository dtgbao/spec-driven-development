# ADR-0001: Allow unlimited loans for each member

## Status

Superseded by ADR-0002

## Date

2026-01-05

## Context

The library has one branch and one copy of each book. The first version needs few rules.

## Decision

`Library.checkout` does not count the loans of a member. The first version stays small.

## Alternatives Considered

**No alternative recorded:** the commit message names no other option, and the desk does not know one.

## Consequences

- A checkout needs only the catalog and the open loan of the book.
- One member can take all the copies of the popular titles.

## Sources

- `src/lending/loans.py` in the first commit: `checkout` has no limit

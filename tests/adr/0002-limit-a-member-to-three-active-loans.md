# ADR-0002: Limit a member to 3 active loans

## Status

Accepted. Supersedes ADR-0001.

## Date

2026-01-19

## Context

Two members took all the popular titles in the first week.

- Other members must find these titles in the library.
- A caller must not be able to skip the rule.

## Decision

`Library.checkout` counts the active loans of the member and refuses the fourth one. `Library` owns all loans, so no caller can skip the limit.

## Alternatives Considered

### Check the limit in each caller

- Pros: a caller can use its own limit.
- Cons: each new caller must know the rule.
- Rejected: one caller that forgets the check breaks the rule.

## Consequences

- The limit holds for each caller of `checkout`.
- A different limit for one member needs a new decision.

## Sources

- `src/lending/loans.py`: `MAX_LOANS` and `Library.checkout`
- `tests/test_loans.py`: the test of the limit

# ADR-0002: Limit a member to 3 active loans

**Status:** Accepted · **Date:** 2026-01-19 · Supersedes ADR-0001

**Context:** Two members took all the popular titles in the first week. Other members must find these titles in the library.

**Decision:** `Library.checkout` counts the active loans of the member and refuses the fourth one. `Library` owns all loans, so no caller can skip the limit.

**Rejected:**
- **A check in each caller:** one caller that forgets the check breaks the rule.

**Consequences:**
- A new caller gets the limit with no work.
- A different limit for one member needs a new decision.

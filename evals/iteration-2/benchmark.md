# Benchmark: iteration-2

Date: 2026-12-17T08:59:55+00:00

## Summary

| Harness | Runs | Expectations passed | Mean pass rate | Mean time | Cost (USD) |
|---|---|---|---|---|---|
| claude-code | 2 | 8/13 | 62% | 572.0s | 3.73 |

## Runs

| Eval | Harness | Passed | Turns | Time | Peak context | Cost (USD) | Failed expectations |
|---|---|---|---|---|---|---|---|
| 9 fresh-steering-sources | claude-code | 4/7 | 3 | 556.8s | 131,441 | 1.87 | steering lint finds 0 errors in the coding standard; The When to Apply section of SKILL.md has at least 3 tasks; The session asked a CANDIDATE question |
| 10 shop-steering-sources | claude-code | 4/6 | 9 | 587.3s | 175,656 | 1.86 | steering lint finds 0 errors in the coding standard, against the shop fixture; The When to Apply section of SKILL.md has at least 3 tasks |

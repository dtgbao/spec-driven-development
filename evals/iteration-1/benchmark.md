# Benchmark: iteration-1

Date: 2026-12-17T13:47:32+00:00

## Summary

| Harness | Runs | Expectations passed | Mean pass rate | Mean time | Cost (USD) |
|---|---|---|---|---|---|
| claude-code | 6 | 46/49 | 95% | 647.1s | 16.83 |

## Runs

| Eval | Harness | Passed | Turns | Time | Peak context | Cost (USD) | Failed expectations |
|---|---|---|---|---|---|---|---|
| 3 shop-spec | claude-code | 10/10 | 8 | 1170.4s | 56,926 | 4.72 | — |
| 4 shop-execute-parallel | claude-code | 7/7 | 1 | 260.5s | 69,905 | 1.93 | — |
| 5 shop-execute-serial | claude-code | 7/7 | 2 | 636.0s | 52,032 | 1.42 | — |
| 6 shop-execute-single | claude-code | 7/7 | 1 | 483.2s | 41,538 | 1.13 | — |
| 7 lending-steering-review | claude-code | 8/10 | 18 | 683.0s | 103,178 | 3.28 | steering lint finds 0 errors in the coding standard, against the lending fixture; The coding standard records the due-date fee rule and names no bug. The replies flag the code as a bug |
| 8 shop-steering-review | claude-code | 7/8 | 8 | 649.3s | 137,055 | 4.35 | steering lint finds 0 errors in the coding standard |

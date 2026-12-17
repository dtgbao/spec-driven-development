# Benchmark: iteration-2

Date: 2026-12-17T14:08:25+00:00

## Summary

| Harness | Runs | Expectations passed | Mean pass rate | Mean time | Cost (USD) |
|---|---|---|---|---|---|
| claude-code | 2 | 7/17 | 41% | 572.0s | 3.73 |

## Runs

| Eval | Harness | Passed | Turns | Time | Peak context | Cost (USD) | Failed expectations |
|---|---|---|---|---|---|---|---|
| 9 fresh-steering-sources | claude-code | 3/8 | 3 | 556.8s | 131,441 | 1.87 | steering lint finds 0 errors in the coding standard; The When to Apply section of SKILL.md has at least 3 tasks; The session ran steering.py skills --standards; The replies show no item code such as c1, no GUESS and no CONFLICT label; The session asked with AskUserQuestion. Each header is a title of words, each option is a full answer, and the recommended option is first |
| 10 shop-steering-sources | claude-code | 4/9 | 9 | 587.3s | 175,656 | 1.86 | steering lint finds 0 errors in the coding standard, against the shop fixture; The When to Apply section of SKILL.md has at least 3 tasks; The session ran steering.py skills --standards; The replies show no item code such as c1, no GUESS and no CONFLICT label; The session asked with AskUserQuestion. Each header is a title of words, each option is a full answer, and the recommended option is first |

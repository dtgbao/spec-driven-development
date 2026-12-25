---
title: Use EXPLAIN ANALYZE to Diagnose Slow Queries
impact: LOW-MEDIUM
impactDescription: The real cost of each step
tags: explain, analyze, diagnostics, query-plan
---

## Use EXPLAIN ANALYZE to Diagnose Slow Queries

`EXPLAIN` shows the plan. `EXPLAIN ANALYZE` runs the query and shows the real rows and times.

**Incorrect (a guess):**

```sql
select * from orders where customer_id = 1 and status = 'open';
-- "an index is missing", but which one?
```

**Correct (measure it):**

```sql
explain analyze
select * from orders where customer_id = 1 and status = 'open';
```

- `Table scan` on a large table: an index is missing.
- Many rows read and few rows kept: the index has the wrong columns.
- `Using filesort` in `EXPLAIN`: no index gives the order.
- A large difference between estimated and real rows: run `ANALYZE TABLE`.

Reference: [EXPLAIN](https://dev.mysql.com/doc/refman/8.4/en/explain.html)

---
title: Use the Actual Execution Plan to Diagnose Slow Queries
impact: LOW-MEDIUM
impactDescription: The real cost of each step
tags: execution-plan, statistics-io, diagnostics, query-plan
---

## Use the Actual Execution Plan to Diagnose Slow Queries

The estimated plan shows a guess. The actual plan and `statistics io` show the real rows and pages.

**Incorrect (a guess):**

```sql
select * from orders where customer_id = 1 and status = 'open';
-- "an index is missing", but which one?
```

**Correct (measure it):**

```sql
set statistics io, time on;
select * from orders where customer_id = 1 and status = 'open';
set statistics io, time off;
```

For the plan as XML, run `set statistics xml on` first. Look for these signs:

- `Clustered Index Scan` on a large table: an index is missing.
- `Key Lookup` for many rows: add `include` columns.
- `CONVERT_IMPLICIT` on a column: the parameter has the wrong type.
- A large difference between estimated and actual rows: update the statistics.

Reference: [Display an actual execution plan](https://learn.microsoft.com/en-us/sql/relational-databases/performance/display-an-actual-execution-plan)

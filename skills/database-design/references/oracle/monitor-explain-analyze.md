---
title: Use DBMS_XPLAN to Diagnose Slow Queries
impact: LOW-MEDIUM
impactDescription: The real cost of each step
tags: explain, dbms-xplan, diagnostics, query-plan
---

## Use DBMS_XPLAN to Diagnose Slow Queries

`explain plan` shows a guess. `display_cursor` shows the plan that ran, with the real rows.

**Incorrect (a guess):**

```sql
explain plan for select * from orders where customer_id = 1 and status = 'open';
select * from table(dbms_xplan.display);
```

**Correct (measure it):**

```sql
select /*+ gather_plan_statistics */ * from orders where customer_id = 1 and status = 'open';
select * from table(dbms_xplan.display_cursor(format => 'ALLSTATS LAST'));
```

- `TABLE ACCESS FULL` on a large table: an index is missing.
- A large difference between `E-Rows` and `A-Rows`: gather the statistics.
- Many `Buffers` for few rows: the index has the wrong columns.
- In SQL*Plus, set `serveroutput off` first.

Reference: [Reading execution plans](https://docs.oracle.com/en/database/oracle/oracle-database/26/tgsql/generating-and-displaying-execution-plans.html)

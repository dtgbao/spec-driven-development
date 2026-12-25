---
title: Use the Statement Digest to Find Slow Queries
impact: LOW-MEDIUM
impactDescription: The queries that cost the most time
tags: performance-schema, sys-schema, monitoring, statistics
---

## Use the Statement Digest to Find Slow Queries

The Performance Schema counts each form of a query and is on by default. The `sys` schema shows it in a readable form.

**Incorrect (no view of the queries):**

```sql
-- the database is slow, but which query is it?
show processlist;
```

**Correct (the queries with the most time):**

```sql
select query, exec_count, total_latency, rows_examined_avg
from sys.statement_analysis
limit 10;

select query, exec_count, db from sys.statements_with_full_table_scans limit 10;
```

The slow query log keeps the full text of a query. Set `long_query_time` for it.

Reference: [The statement_analysis View](https://dev.mysql.com/doc/refman/8.4/en/sys-statement-analysis.html)

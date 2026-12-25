---
title: Use Query Store to Find Slow Queries
impact: LOW-MEDIUM
impactDescription: The queries that cost the most time
tags: query-store, monitoring, statistics, performance
---

## Use Query Store to Find Slow Queries

Query Store saves the queries, their plans and their times, also after a restart. A new database has it on from 2022.

**Incorrect (a view that is empty after a restart):**

```sql
select top (10) total_elapsed_time, execution_count from sys.dm_exec_query_stats
order by total_elapsed_time desc;
```

**Correct (turn it on, then read it):**

```sql
alter database current set query_store = on (operation_mode = read_write);
go
select top (10) t.query_sql_text, sum(s.count_executions) as runs,
  sum(s.avg_duration * s.count_executions) / 1000 as total_ms
from sys.query_store_query_text t
join sys.query_store_query q on q.query_text_id = t.query_text_id
join sys.query_store_plan p on p.query_id = q.query_id
join sys.query_store_runtime_stats s on s.plan_id = p.plan_id
group by t.query_sql_text
order by total_ms desc;
```

It also shows a query that became slow because its plan changed.

Reference: [Query Store](https://learn.microsoft.com/en-us/sql/relational-databases/performance/monitoring-performance-by-using-the-query-store)

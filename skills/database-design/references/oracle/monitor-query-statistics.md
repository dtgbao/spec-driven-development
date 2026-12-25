---
title: Use V$SQLSTATS to Find Slow Queries
impact: LOW-MEDIUM
impactDescription: The queries that cost the most time
tags: v-sqlstats, monitoring, statistics, awr
---

## Use V$SQLSTATS to Find Slow Queries

`v$sqlstats` counts each query that is in memory. It needs no extra license.

**Incorrect (AWR without a check of the license):**

```sql
select * from dba_hist_sqlstat;  -- needs the Diagnostics Pack
```

**Correct (the queries with the most time):**

```sql
select sql_id, executions, round(elapsed_time / 1000) as total_ms, buffer_gets, sql_text
from v$sqlstats
order by elapsed_time desc
fetch first 10 rows only;
```

**Edition**: AWR and ASH need Enterprise with the Diagnostics Pack. Oracle does not stop you, but it can find the use in an audit. Statspack is free.

Reference: [V$SQLSTATS](https://docs.oracle.com/en/database/oracle/oracle-database/26/refrn/V-SQLSTATS.html)

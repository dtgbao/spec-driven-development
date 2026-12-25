---
title: Keep Table Statistics Fresh
impact: MEDIUM
impactDescription: Better plans after a large change
tags: statistics, update-statistics, maintenance
---

## Keep Table Statistics Fresh

SQL Server has no `VACUUM`. It updates the statistics after many rows change. After a large import, the plans can use old numbers until then.

**Incorrect (statistics from before a large import):**

```sql
select * from orders where status = 'open';
-- the estimate of the rows is wrong
```

**Correct (update them after a large change):**

```sql
update statistics orders;

select s.name, p.last_updated, p.rows, p.modification_counter
from sys.stats s
cross apply sys.dm_db_stats_properties(s.object_id, s.stats_id) p
where s.object_id = object_id('orders');
```

With `read_committed_snapshot` on, an old transaction keeps old row versions in `tempdb`. So look for old transactions too:

```sql
select transaction_id, transaction_begin_time from sys.dm_tran_active_transactions order by transaction_begin_time;
```

Reference: [Statistics](https://learn.microsoft.com/en-us/sql/relational-databases/statistics/statistics)

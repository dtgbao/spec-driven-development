---
title: Keep Table Statistics Fresh
impact: MEDIUM
impactDescription: Better plans after a large change
tags: statistics, dbms-stats, maintenance
---

## Keep Table Statistics Fresh

Oracle has no `VACUUM`. A job gathers the statistics each night. After a large import, the plans use old numbers until then.

**Incorrect (statistics from before a large import):**

```sql
select * from orders where status = 'open';
-- the estimate of the rows is wrong
```

**Correct (gather them after a large change):**

```sql
exec dbms_stats.gather_table_stats(user, 'ORDERS')

select table_name, num_rows, last_analyzed, stale_stats from user_tab_statistics
where table_name = 'ORDERS';
```

Do not use `analyze table` for this. A long query needs old row versions, and `ORA-01555` means that Oracle did not have them any more. Make the query shorter, or `undo_retention` larger.

Reference: [Gathering optimizer statistics](https://docs.oracle.com/en/database/oracle/oracle-database/26/tgsql/gathering-optimizer-statistics.html)

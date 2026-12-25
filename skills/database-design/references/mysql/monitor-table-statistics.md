---
title: Keep Table Statistics Fresh, and End Old Transactions
impact: MEDIUM
impactDescription: Better plans, and less old data
tags: statistics, analyze-table, undo, maintenance
---

## Keep Table Statistics Fresh, and End Old Transactions

MySQL has no `VACUUM`. It updates the statistics after 10 percent of the rows change. An old transaction keeps all older row versions, so the undo log grows.

**Incorrect (statistics from before a large import):**

```sql
explain select * from orders where status = 'open';
-- the estimate of the rows is wrong
```

**Correct (update them after a large change):**

```sql
analyze table orders;
analyze table orders update histogram on status;
```

Look for old transactions and unused indexes:

```sql
select trx_id, trx_started from information_schema.innodb_trx order by trx_started limit 5;
select * from sys.schema_unused_indexes;
```

Reference: [ANALYZE TABLE](https://dev.mysql.com/doc/refman/8.4/en/analyze-table.html)

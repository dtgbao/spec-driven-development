---
title: Partition a Log That You Delete by Date
impact: MEDIUM-HIGH
impactDescription: Old data goes away at once
tags: partitioning, large-tables, retention, schema
---

## Partition a Log That You Delete by Date

A partitioned table can empty one month at once. Each unique index must have the partition column. All editions have partitions from 2016 SP1.

**Incorrect (a slow delete of millions of rows):**

```sql
delete from events where created_at < '2027-01-01';
```

**Correct (one partition for each month):**

```sql
create partition function by_month (datetime2(3))
  as range right for values ('2027-01-01', '2027-02-01', '2027-03-01');
create partition scheme by_month as partition by_month all to ([primary]);
go
create table events_log (
  id bigint identity,
  created_at datetime2(3) not null,
  body nvarchar(max) not null,
  primary key (id, created_at)
) on by_month (created_at);
go
truncate table events_log with (partitions (1));
```

A job must add the next month with `split range` before its first row comes.

Reference: [Partitioned tables and indexes](https://learn.microsoft.com/en-us/sql/relational-databases/partitions/partitioned-tables-and-indexes)

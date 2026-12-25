---
title: Partition a Log That You Delete by Date
impact: MEDIUM-HIGH
impactDescription: Old data goes away at once
tags: partitioning, large-tables, retention, schema
---

## Partition a Log That You Delete by Date

A partitioned InnoDB table cannot have a foreign key, and no foreign key can point to it. Each unique key must have the partition column. So use partitions for a large log, not for the tables of the domain.

**Incorrect (a slow delete of millions of rows):**

```sql
delete from events where created_at < '2027-01-01';
```

**Correct (one partition for each month):**

```sql
create table events_log (
  id bigint unsigned auto_increment,
  created_at datetime(6) not null,
  body json not null,
  primary key (id, created_at)
) partition by range columns (created_at) (
  partition p2027_01 values less than ('2027-02-01'),
  partition p2027_02 values less than ('2027-03-01')
);

alter table events_log drop partition p2027_01;
```

A row with no partition fails, so a job must add the next partitions.

Reference: [Restrictions and Limitations on Partitioning](https://dev.mysql.com/doc/refman/8.4/en/partitioning-limitations.html)

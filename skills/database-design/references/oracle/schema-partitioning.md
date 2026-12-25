---
title: Partition a Log That You Delete by Date
impact: MEDIUM-HIGH
impactDescription: Old data goes away at once
tags: partitioning, large-tables, retention, interval, schema
---

## Partition a Log That You Delete by Date

A partitioned table can drop one month at once. **Edition**: Standard Edition 2 has no partitions, and on Enterprise they are an option that costs more. So they are a decision of the user.

**Incorrect (a slow delete of millions of rows):**

```sql
delete from events where created_at < timestamp '2027-01-01 00:00:00';
```

**Correct (one partition for each month):**

```sql
create table events_log (
  id number(19) generated always as identity,
  created_at timestamp not null,
  body clob not null check (body is json),
  primary key (id, created_at) using index local
) partition by range (created_at) interval (numtoyminterval(1, 'month'))
  (partition p2027_01 values less than (timestamp '2027-02-01 00:00:00'));

insert into events_log (created_at, body) values (timestamp '2027-03-05 00:00:00', '{}');
alter table events_log drop partition for (timestamp '2027-03-05 00:00:00');
```

`interval` creates the next partition when its first row comes. With no partitions, delete the old rows in small batches.

Reference: [Partitioning concepts](https://docs.oracle.com/en/database/oracle/oracle-database/26/vldbg/partition-concepts.html)

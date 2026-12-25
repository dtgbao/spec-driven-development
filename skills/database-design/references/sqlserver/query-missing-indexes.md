---
title: Add Indexes on WHERE and JOIN Columns
impact: CRITICAL
impactDescription: No full scan on a large table
tags: indexes, performance, clustered-index-scan, query-optimization
---

## Add Indexes on WHERE and JOIN Columns

A filter or a join on a column with no index reads the full table. A parameter with the wrong type can have the same effect: an `nvarchar` value for a `varchar` column can stop the index seek.

**Incorrect (a scan, because no index has the column):**

```sql
select * from orders where status = 'open';
```

**Correct (an index seek):**

```sql
create index orders_status_idx on orders (status);

select id, status from orders where status = 'open';
```

Many drivers send each text as `nvarchar`. Set the type of the parameter to the type of the column:

```sql
exec sp_executesql N'select id from orders where status = @status', N'@status varchar(20)', @status = 'open';
```

Reference: [Index design guide](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-index-design-guide)

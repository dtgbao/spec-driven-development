---
title: Put All Columns of a Frequent Query in the Index
impact: MEDIUM-HIGH
impactDescription: No second lookup in the clustered index
tags: indexes, covering-index, using-index, clustered-index
---

## Put All Columns of a Frequent Query in the Index

MySQL has no `INCLUDE`. A secondary index has the primary key, and each other column needs a lookup in the clustered index. Add the columns that the query only reads at the end of the key.

**Incorrect (one more lookup for each row):**

```sql
create index orders_status_created_idx on orders (status, created_at);

select created_at, total from orders where status = 'open';
```

**Correct (`Using index` in EXPLAIN):**

```sql
create index orders_status_created_total_idx on orders (status, created_at, total);

select id, created_at, total from orders where status = 'open';
```

Do this only for a frequent query. Each column makes the index larger and each write slower.

Reference: [Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html)

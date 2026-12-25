---
title: Add Indexes on WHERE and JOIN Columns
impact: CRITICAL
impactDescription: No full table scan on a large table
tags: indexes, performance, full-table-scan, query-optimization
---

## Add Indexes on WHERE and JOIN Columns

A filter or a join on a column with no index reads the full table. In InnoDB, an `UPDATE` or a `DELETE` with no index also locks each row that it reads.

**Incorrect (full scan, `type: ALL` in EXPLAIN):**

```sql
select * from orders where status = 'open';
```

**Correct (index lookup, `type: ref` in EXPLAIN):**

```sql
create index orders_status_idx on orders (status);

select * from orders where status = 'open';
```

A function on the column stops the use of the index. Index the expression in its place:

```sql
create index customers_email_lower_idx on customers ((lower(email)));

select * from customers where lower(email) = 'a@example.com';
```

Reference: [How MySQL Uses Indexes](https://dev.mysql.com/doc/refman/8.4/en/mysql-indexes.html)

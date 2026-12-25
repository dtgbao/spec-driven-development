---
title: Add Indexes on WHERE and JOIN Columns
impact: CRITICAL
impactDescription: No full table scan on a large table
tags: indexes, performance, full-table-scan, query-optimization
---

## Add Indexes on WHERE and JOIN Columns

A filter or a join on a column with no index reads the full table. A function on the column, or a value with another type, also stops the use of the index.

**Incorrect (`TABLE ACCESS FULL` in the plan):**

```sql
select * from orders where status = 'open';
```

**Correct (`INDEX RANGE SCAN` in the plan):**

```sql
create index orders_status_idx on orders (status);

select * from orders where status = 'open';
```

If the query needs a function, index the expression:

```sql
create index customers_email_lower_idx on customers (lower(email));

select * from customers where lower(email) = 'a@example.com';
```

Reference: [CREATE INDEX](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/CREATE-INDEX.html)

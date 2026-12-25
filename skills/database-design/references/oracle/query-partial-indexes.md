---
title: Use a Function-Based Index for a Part of the Rows
impact: HIGH
impactDescription: A smaller index and faster writes
tags: indexes, function-based-index, partial-index, null
---

## Use a Function-Based Index for a Part of the Rows

Oracle has no `WHERE` on an index. It does not index a row when all its key columns are null. So an expression that is null for the other rows makes a partial index.

**Incorrect (not possible in Oracle):**

```sql
create index orders_open_idx on orders (created_at) where status = 'open';
```

**Correct (only the open orders are in the index):**

```sql
create index orders_open_idx on orders (case when status = 'open' then created_at end);

select * from orders
where case when status = 'open' then created_at end < timestamp '2027-01-01 00:00:00';
```

The query must have the same expression. A unique index of this form limits only a part of the rows:

```sql
create unique index orders_one_open_key on orders (case when status = 'open' then customer_id end);
```

Reference: [CREATE INDEX](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/CREATE-INDEX.html)

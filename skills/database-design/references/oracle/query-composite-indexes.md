---
title: Create Composite Indexes for Multi-Column Queries
impact: HIGH
impactDescription: One index range in place of a filter on many rows
tags: indexes, composite-index, multi-column, query-optimization
---

## Create Composite Indexes for Multi-Column Queries

Put the columns with `=` first, then the column of the range or the sort.

**Incorrect (two indexes for one query):**

```sql
create index orders_a_idx on orders (customer_id);
create index orders_b_idx on orders (created_at);
```

**Correct (one index for the filter and the sort):**

```sql
create index orders_customer_created_idx on orders (customer_id, created_at);

select * from orders
where customer_id = 1 and created_at > timestamp '2027-01-01 00:00:00'
order by created_at;
```

Oracle can use the index without its first column (`INDEX SKIP SCAN`). This is fast only if the first column has few values, so do not design for it.

Reference: [CREATE INDEX](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/CREATE-INDEX.html)

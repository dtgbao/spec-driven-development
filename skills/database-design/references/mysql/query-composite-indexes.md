---
title: Create Composite Indexes for Multi-Column Queries
impact: HIGH
impactDescription: One index range in place of a filter on many rows
tags: indexes, composite-index, multi-column, query-optimization
---

## Create Composite Indexes for Multi-Column Queries

Put the columns with `=` first, then the column of the range or the sort. A range stops the use of the columns after it. MySQL has no partial index, so put the filter column first instead.

**Incorrect (two indexes, and MySQL usually selects one):**

```sql
create index orders_a_idx on orders (customer_id);
create index orders_b_idx on orders (created_at);
```

**Correct (one index for the filter and the sort):**

```sql
create index orders_customer_created_idx on orders (customer_id, created_at);

select * from orders
where customer_id = 1 and created_at > '2027-01-01'
order by created_at;
```

The index also serves a query on `customer_id` alone. It does not serve a query on `created_at` alone.

Reference: [Multiple-Column Indexes](https://dev.mysql.com/doc/refman/8.4/en/multiple-column-indexes.html)

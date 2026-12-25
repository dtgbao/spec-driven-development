---
title: Use INCLUDE to Avoid Key Lookups
impact: MEDIUM-HIGH
impactDescription: No second lookup in the table
tags: indexes, covering-index, include, key-lookup
---

## Use INCLUDE to Avoid Key Lookups

A nonclustered index has its key and the clustered key. For each other column, SQL Server reads the row in the table. `include` adds the columns that the query only reads.

**Incorrect (a key lookup for each row):**

```sql
create index orders_status_idx on orders (status, created_at);

select created_at, total from orders where status = 'open';
```

**Correct (all columns are in the index):**

```sql
create index orders_status_created_idx on orders (status, created_at) include (total);

select created_at, total from orders where status = 'open';
```

Do this only for a frequent query, because each column makes the index larger.

Reference: [Create indexes with included columns](https://learn.microsoft.com/en-us/sql/relational-databases/indexes/create-indexes-with-included-columns)

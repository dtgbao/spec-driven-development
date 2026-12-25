---
title: Use Filtered Indexes for Selective Queries
impact: HIGH
impactDescription: A smaller index and faster writes
tags: indexes, filtered-index, query-optimization, storage
---

## Use Filtered Indexes for Selective Queries

A filtered index has only the rows of its condition. The query must have the same condition as a constant: with a parameter, SQL Server usually cannot use the index.

**Incorrect (the index has all the old rows):**

```sql
create index orders_created_idx on orders (created_at);

select id from orders where status = 'open' order by created_at;
```

**Correct (only the open orders):**

```sql
create index orders_open_idx on orders (created_at) where status = 'open';

select id from orders where status = 'open' order by created_at;
```

A unique index permits only one null. A filter permits more of them:

```sql
create unique index customers_email_key on customers (email) where email is not null;
```

Each session that writes to the table needs `quoted_identifier on`. The usual drivers set it.

Reference: [Create filtered indexes](https://learn.microsoft.com/en-us/sql/relational-databases/indexes/create-filtered-indexes)

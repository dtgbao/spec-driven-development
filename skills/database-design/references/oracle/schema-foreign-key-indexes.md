---
title: Index Foreign Key Columns
impact: HIGH
impactDescription: No lock of the full child table
tags: foreign-key, indexes, joins, locks, schema
---

## Index Foreign Key Columns

Oracle does not create an index for a foreign key. Without one, a delete of a parent, or a change of its key, locks the full child table.

**Incorrect (no index on the foreign key):**

```sql
create table bad_items (
  id number(19) generated always as identity primary key,
  order_id number(19) not null references orders (id) on delete cascade
);
```

**Correct (each foreign key has an index):**

```sql
create table order_items (
  order_id number(19) not null references orders (id) on delete cascade,
  line_no number(5) not null,
  product_id number(19) not null references products (id),
  primary key (order_id, line_no)  -- serves order_id
);
create index order_items_product_idx on order_items (product_id);
```

Oracle has no `ON UPDATE CASCADE`. So a key must never change.

Reference: [Locks and foreign keys](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/data-concurrency-and-consistency.html)

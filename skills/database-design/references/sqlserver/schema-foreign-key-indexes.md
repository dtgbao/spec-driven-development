---
title: Index Foreign Key Columns
impact: HIGH
impactDescription: Fast joins and deletes of a parent
tags: foreign-key, indexes, joins, cascade, schema
---

## Index Foreign Key Columns

SQL Server does not create an index for a foreign key. Without one, a join or a delete of a parent reads the full child table.

**Incorrect (no index on the foreign key):**

```sql
create table bad_items (
  id bigint identity primary key,
  order_id bigint not null references orders (id) on delete cascade
);
```

**Correct (each foreign key has an index):**

```sql
create table order_items (
  order_id bigint not null references orders (id) on delete cascade,
  line_no int not null,
  product_id bigint not null references products (id),
  primary key (order_id, line_no),  -- serves order_id
  index order_items_product_idx (product_id)
);
```

SQL Server refuses a second cascade path to the same table (error 1785). Use `no action` there, and delete the rows in the app.

Reference: [Primary and foreign key constraints](https://learn.microsoft.com/en-us/sql/relational-databases/tables/primary-and-foreign-key-constraints)

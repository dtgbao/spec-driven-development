---
title: Do Not Add a Second Index for a Foreign Key
impact: HIGH
impactDescription: No useless index
tags: foreign-key, indexes, joins, schema
---

## Do Not Add a Second Index for a Foreign Key

InnoDB needs an index on the foreign key columns. It creates one if no index starts with them. So an index that you add before is sufficient, and one more is only a cost.

**Incorrect (two indexes for the same column):**

```sql
create table bad_items (
  order_id bigint unsigned not null,
  foreign key (order_id) references orders (id)
);
create index bad_items_order_idx on bad_items (order_id);
```

**Correct (the primary key serves the foreign key):**

```sql
create table order_items (
  order_id bigint unsigned not null,
  line_no int not null,
  product_id bigint unsigned not null,
  primary key (order_id, line_no),  -- serves order_id
  foreign key (order_id) references orders (id) on delete cascade,
  foreign key (product_id) references products (id)  -- MySQL adds this index
);
```

The two columns must have the same type, also `unsigned`.

Reference: [FOREIGN KEY Constraints](https://dev.mysql.com/doc/refman/8.4/en/create-table-foreign-keys.html)

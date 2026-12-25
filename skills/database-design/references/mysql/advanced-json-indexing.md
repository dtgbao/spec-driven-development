---
title: Index JSON Values for Efficient Querying
impact: MEDIUM
impactDescription: No full scan for a JSON filter
tags: json, functional-index, multi-valued-index, generated-column
---

## Index JSON Values for Efficient Querying

You cannot index a full `json` column. Index one value of it, or the values of one array.

**Incorrect (reads each row):**

```sql
select * from products where attributes->>'$.brand' = 'Nike';
```

**Correct (a generated column for a value, a multi-valued index for an array):**

```sql
alter table products
  add column brand varchar(80) generated always as (attributes->>'$.brand') virtual,
  add index products_brand_idx (brand);
select * from products where brand = 'Nike';

create index products_tags_idx on products ((cast(attributes->'$.tags' as char(40) array)));
select * from products where 'red' member of (attributes->'$.tags');
```

If each row has the value, use a normal column.

Reference: [Generated Columns and Indexes](https://dev.mysql.com/doc/refman/8.4/en/create-table-secondary-indexes.html)

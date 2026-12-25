---
title: Index JSON Values for Efficient Querying
impact: MEDIUM
impactDescription: No full scan for a JSON filter
tags: json, computed-column, index, json-value
---

## Index JSON Values for Efficient Querying

Index one value of the JSON through a computed column. The query can use the column or the same expression.

**Incorrect (reads each row):**

```sql
select id from products where json_value(attributes, '$.brand') = 'Nike';
```

**Correct (an index on a computed column):**

```sql
alter table products add brand as cast(json_value(attributes, '$.brand') as nvarchar(80));
go
create index products_brand_idx on products (brand);
go
select id from products where brand = N'Nike';
```

From 2025, a `json` column can have a JSON index for many paths. If each row has the value, use a normal column.

Reference: [Index JSON data](https://learn.microsoft.com/en-us/sql/relational-databases/json/index-json-data)

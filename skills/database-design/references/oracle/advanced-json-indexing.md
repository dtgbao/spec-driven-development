---
title: Index JSON Values for Efficient Querying
impact: MEDIUM
impactDescription: No full scan for a JSON filter
tags: json, function-based-index, json-value, search-index
---

## Index JSON Values for Efficient Querying

Index one value of the JSON with `json_value`. The query must have the same expression.

**Incorrect (reads each row):**

```sql
select id from products where json_value(attributes, '$.brand') = 'Nike';
```

**Correct (an index on the value):**

```sql
create index products_brand_idx on products (json_value(attributes, '$.brand' returning varchar2(80) null on error));

select id from products
where json_value(attributes, '$.brand' returning varchar2(80) null on error) = 'Nike';
```

For a search in all paths, use a JSON search index. It needs Oracle Text:

```sql
create search index products_attributes_ft on products (attributes) for json;
```

The type `json` exists from version 21. Before that, use a `clob` or a `varchar2` with `check (attributes is json)`. If each row has the value, use a normal column.

Reference: [Indexes for JSON data](https://docs.oracle.com/en/database/oracle/oracle-database/26/adjsn/indexes-for-json-data-new.html)

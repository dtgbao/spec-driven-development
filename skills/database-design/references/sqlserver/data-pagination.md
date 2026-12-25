---
title: Use Cursor-Based Pagination Instead of OFFSET
impact: MEDIUM-HIGH
impactDescription: The same speed for each page
tags: pagination, cursor, keyset, offset, performance
---

## Use Cursor-Based Pagination Instead of OFFSET

`OFFSET` reads and drops all rows before the page. Start after the last key of the previous page instead.

**Incorrect (reads 200,020 rows for 20):**

```sql
select * from products order by id offset 200000 rows fetch next 20 rows only;
```

**Correct (starts in the index):**

```sql
select top (20) * from products where id > 200000 order by id;
```

SQL Server cannot compare two columns as one value. Write the condition in full:

```sql
select top (20) * from orders
where created_at >= '2027-01-15' and (created_at > '2027-01-15' or id > 12345)
order by created_at, id;
```

Reference: [ORDER BY](https://learn.microsoft.com/en-us/sql/t-sql/queries/select-order-by-clause-transact-sql)

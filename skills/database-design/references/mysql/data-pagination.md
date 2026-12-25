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
select * from products order by id limit 20 offset 200000;
```

**Correct (starts in the index):**

```sql
select * from products where id > 200000 order by id limit 20;
```

For two sort columns, write the condition in full. MySQL does not use an index range for `(created_at, id) > (…)`:

```sql
select * from orders
where created_at >= '2027-01-15' and (created_at > '2027-01-15' or id > 12345)
order by created_at, id limit 20;
```

Reference: [Range Optimization](https://dev.mysql.com/doc/refman/8.4/en/range-optimization.html)

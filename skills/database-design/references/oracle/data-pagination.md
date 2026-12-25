---
title: Use Cursor-Based Pagination Instead of OFFSET
impact: MEDIUM-HIGH
impactDescription: The same speed for each page
tags: pagination, cursor, keyset, fetch-first, performance
---

## Use Cursor-Based Pagination Instead of OFFSET

`OFFSET` reads and drops all rows before the page. Start after the last key of the previous page instead.

**Incorrect (reads 200,020 rows for 20):**

```sql
select * from products order by id offset 200000 rows fetch next 20 rows only;
```

**Correct (starts in the index):**

```sql
select * from products where id > 200000 order by id fetch first 20 rows only;
```

Version 19 refuses `(created_at, id) > (…)`. This form works in all versions:

```sql
select * from orders
where created_at >= timestamp '2027-01-15 00:00:00'
  and (created_at > timestamp '2027-01-15 00:00:00' or id > 12345)
order by created_at, id
fetch first 20 rows only;
```

Reference: [SELECT](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/SELECT.html)

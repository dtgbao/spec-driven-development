---
title: Use Prepared Statements Correctly with Pooling
impact: HIGH
impactDescription: No unknown statement errors, and no statement leaks
tags: prepared-statements, connection-pooling, max-prepared-stmt-count
---

## Use Prepared Statements Correctly with Pooling

A prepared statement belongs to one session. Another connection does not know it, and a statement that nobody closes stays until the session ends. The full server has one limit, `max_prepared_stmt_count`.

**Incorrect (prepared for each request, and never closed):**

```sql
prepare find_order from 'select * from orders where id = ?';
-- the next request gets another connection: unknown statement
```

**Correct (prepare, run and close on one connection):**

```sql
prepare find_order from 'select * from orders where id = ?';
set @id = 1;
execute find_order using @id;
deallocate prepare find_order;
```

Let the driver do this. Turn on its statement cache. The size of the cache, times the number of connections, must stay below the limit.

Reference: [Prepared Statements](https://dev.mysql.com/doc/refman/8.4/en/sql-prepared-statements.html)

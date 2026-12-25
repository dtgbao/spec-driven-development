---
title: Use Parameters with sp_executesql
impact: HIGH
impactDescription: One plan for all values, and no SQL injection
tags: prepared-statements, parameters, plan-cache, connection-pooling
---

## Use Parameters with sp_executesql

SQL Server saves a plan for each text of a query. A value in the text makes a new plan each time. `sp_executesql` shares one plan between all sessions, so it is safe in a pool.

**Incorrect (a new plan for each customer):**

```sql
exec ('select id from orders where customer_id = ' + '1');
exec ('select id from orders where customer_id = ' + '2');
```

**Correct (one plan):**

```sql
exec sp_executesql N'select id from orders where customer_id = @id', N'@id bigint', @id = 1;
exec sp_executesql N'select id from orders where customer_id = @id', N'@id bigint', @id = 2;
```

The first values select the plan. If the number of rows differs much between values, add `option (recompile)` to that query.

Reference: [sp_executesql](https://learn.microsoft.com/en-us/sql/relational-databases/system-stored-procedures/sp-executesql-transact-sql)

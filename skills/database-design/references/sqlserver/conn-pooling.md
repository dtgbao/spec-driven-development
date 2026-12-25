---
title: Use Connection Pooling for All Applications
impact: CRITICAL
impactDescription: No new login for each request
tags: connection-pooling, performance, scalability
---

## Use Connection Pooling for All Applications

The Microsoft drivers have a pool, usually with 100 connections for each different connection string. A string that changes for each user makes a new pool for each user.

**Incorrect (one pool for each user):**

```sql
-- Server=db;Database=shop;Application Name=shop-user-4711
-- Server=db;Database=shop;Application Name=shop-user-4712
select program_name, count(*) from sys.dm_exec_sessions group by program_name;
```

**Correct (one string for the app, with a limit):**

```sql
-- Server=db;Database=shop;Application Name=shop;Max Pool Size=50
select program_name, count(*) as sessions
from sys.dm_exec_sessions
where is_user_process = 1
group by program_name;
```

Close each connection as soon as the query ends, so that it goes back to the pool.

Reference: [Connection pooling](https://learn.microsoft.com/en-us/sql/connect/ado-net/sql-server-connection-pooling)

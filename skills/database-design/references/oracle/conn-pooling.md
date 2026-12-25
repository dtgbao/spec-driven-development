---
title: Use Connection Pooling for All Applications
impact: CRITICAL
impactDescription: No new process for each request
tags: connection-pooling, drcp, performance, scalability
---

## Use Connection Pooling for All Applications

Oracle usually starts one server process for each connection, and that is slow. Use the pool of the driver. If many copies of the app each have a small pool, add the pool of the server (DRCP).

**Incorrect (one connection for each request):**

```sql
-- 500 requests at the same time = 500 server processes
select count(*) from v$session where type = 'USER';
```

**Correct (a small pool with a fixed size):**

```sql
-- UCP or python-oracledb: min = max = 20 for each copy of the app
-- DRCP: add :pooled to the connection address, for example db:1521/shop:pooled
select server, status, count(*) from v$session where type = 'USER' group by server, status;
```

A pool with a fixed size does not open many connections at once when the load increases.

Reference: [Database Resident Connection Pooling](https://docs.oracle.com/en/database/oracle/oracle-database/26/adfns/performance-and-scalability.html)

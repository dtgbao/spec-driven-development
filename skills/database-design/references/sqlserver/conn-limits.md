---
title: Limit the Pool, Not the Server
impact: CRITICAL
impactDescription: No worker shortage under load
tags: connections, worker-threads, max-pool-size, limits
---

## Limit the Pool, Not the Server

The server permits 32,767 connections, so this limit does not protect it. Active requests need worker threads, and those end first. The sum of all pools is the real limit.

**Incorrect (a pool that has no relation to the server):**

```sql
-- 20 copies of the app x Max Pool Size=500 = 10,000 connections
select max_workers_count from sys.dm_os_sys_info;
```

**Correct (compare the pools with the workers):**

```sql
select
  (select max_workers_count from sys.dm_os_sys_info) as workers,
  (select count(*) from sys.dm_exec_requests) as active_requests,
  (select count(*) from sys.dm_exec_sessions where is_user_process = 1) as sessions;
```

Keep the default of 0 for `user connections` and `max worker threads`. Azure SQL has a fixed limit for each service level.

Reference: [Max worker threads](https://learn.microsoft.com/en-us/sql/database-engine/configure-windows/configure-the-max-worker-threads-server-configuration-option)

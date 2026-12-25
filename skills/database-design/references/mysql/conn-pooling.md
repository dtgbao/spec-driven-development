---
title: Use Connection Pooling for All Applications
impact: CRITICAL
impactDescription: No new connection for each request
tags: connection-pooling, performance, scalability
---

## Use Connection Pooling for All Applications

MySQL gives one thread to each connection by default. A new connection for each request costs time and memory. Use the pool of the driver, and add a proxy only when many processes share one server.

**Incorrect (one connection for each request):**

```sql
-- 500 requests at the same time = 500 server threads
show status like 'Threads_connected';
```

**Correct (a small pool, with its limit in the server):**

```sql
-- pool size x copies of the app < max_connections
show variables like 'max_connections';
show status like 'Max_used_connections';
```

A pooled connection keeps its session variables, its temporary tables and its `get_lock` locks. Reset the session when it goes back to the pool.

Reference: [Connection Interfaces](https://dev.mysql.com/doc/refman/8.4/en/connection-interfaces.html)

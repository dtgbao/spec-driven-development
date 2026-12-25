---
title: Configure Idle Connection Timeouts
impact: HIGH
impactDescription: Idle connections and their locks go away
tags: connections, timeout, idle, wait-timeout
---

## Configure Idle Connection Timeouts

`wait_timeout` closes an idle connection after 8 hours by default. An idle transaction keeps its locks for all that time.

**Incorrect (the default of 8 hours):**

```sql
show variables like 'wait_timeout';  -- 28800
```

**Correct (a short limit for the session of the app):**

```sql
set session wait_timeout = 300;
set session innodb_lock_wait_timeout = 10;
```

The pool must close its idle connections before the server does. Else the app gets a closed connection. MySQL has no timeout only for an idle transaction, so find old ones:

```sql
select trx_mysql_thread_id, trx_started from information_schema.innodb_trx order by trx_started;
```

Reference: [Server System Variables](https://dev.mysql.com/doc/refman/8.4/en/server-system-variables.html)

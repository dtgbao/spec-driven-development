---
title: Configure Idle Session Timeouts
impact: HIGH
impactDescription: Idle sessions and their locks go away
tags: connections, timeout, idle, max-idle-blocker-time
---

## Configure Idle Session Timeouts

An idle session keeps its transaction and its locks. `max_idle_blocker_time` ends an idle session that another session waits for. `max_idle_time` ends each idle session.

**Incorrect (no limit, the default):**

```sql
select name, value from v$parameter where name in ('max_idle_time', 'max_idle_blocker_time');  -- 0
```

**Correct (end an idle session that blocks others):**

```sql
alter system set max_idle_blocker_time = 5;  -- minutes
```

With `max_idle_time`, the pool must close its idle connections before the server does. Else the app gets a closed connection.

Reference: [MAX_IDLE_BLOCKER_TIME](https://docs.oracle.com/en/database/oracle/oracle-database/26/refrn/MAX_IDLE_BLOCKER_TIME.html)

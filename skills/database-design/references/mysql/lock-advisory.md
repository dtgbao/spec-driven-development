---
title: Use Named Locks for Application-Level Locking
impact: MEDIUM
impactDescription: One worker for a task, with no table of locks
tags: get-lock, coordination, application-locks
---

## Use Named Locks for Application-Level Locking

`get_lock` locks a name for the session. It does not end with the transaction. In a pool, a lock that you forget goes to the next request with the connection.

**Incorrect (the commit does not release the lock):**

```sql
start transaction;
select get_lock('shop.daily_report', 0);
commit;  -- the session still has the lock
```

**Correct (release it, also after an error):**

```sql
select get_lock('shop.daily_report', 0);  -- 1: you have it, 0: another session has it
-- do the work
select release_lock('shop.daily_report');
```

The name is for the full server, so start it with the name of the app. It has 64 characters or less.

Reference: [Locking Functions](https://dev.mysql.com/doc/refman/8.4/en/locking-functions.html)

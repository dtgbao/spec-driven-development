---
title: Use DBMS_LOCK for Application-Level Locking
impact: MEDIUM
impactDescription: One worker for a task, with no table of locks
tags: dbms-lock, coordination, application-locks
---

## Use DBMS_LOCK for Application-Level Locking

`dbms_lock` locks a name. By default, the lock stays until the session ends, so a pool can keep it. Set `release_on_commit`. The result 0 means that you have the lock.

**Incorrect (the commit does not release the lock):**

```sql
declare
  handle varchar2(128);
  result integer;
begin
  dbms_lock.allocate_unique('shop.daily_report', handle);
  result := dbms_lock.request(handle, dbms_lock.x_mode, timeout => 0);
  commit;
end;
/
```

**Correct (a lock that ends with the transaction):**

```sql
declare
  handle varchar2(128);
  result integer;
begin
  dbms_lock.allocate_unique('shop.daily_report', handle);
  result := dbms_lock.request(handle, dbms_lock.x_mode, timeout => 0, release_on_commit => true);
  if result = 0 then
    null;  -- do the work here
  end if;
  commit;
end;
/
```

The user needs `grant execute on dbms_lock`. `allocate_unique` commits, so call it before the transaction has changes.

Reference: [DBMS_LOCK](https://docs.oracle.com/en/database/oracle/oracle-database/26/arpls/DBMS_LOCK.html)

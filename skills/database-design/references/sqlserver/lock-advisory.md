---
title: Use sp_getapplock for Application-Level Locking
impact: MEDIUM
impactDescription: One worker for a task, with no table of locks
tags: sp-getapplock, coordination, application-locks
---

## Use sp_getapplock for Application-Level Locking

`sp_getapplock` locks a name. By default, the lock ends with the transaction, so a pool cannot keep it. A negative result means that you do not have the lock.

**Incorrect (a table row as a lock):**

```sql
create table app_locks (name varchar(80) primary key);
insert into app_locks (name) values ('daily_report');  -- stays after a crash
```

**Correct (a lock that ends with the transaction):**

```sql
set xact_abort on;
begin transaction;
declare @result int;
exec @result = sp_getapplock @Resource = 'daily_report', @LockMode = 'Exclusive', @LockTimeout = 0;
if @result >= 0
  print 'do the work here';
commit;
```

Always read the result, because the procedure gives no error.

Reference: [sp_getapplock](https://learn.microsoft.com/en-us/sql/relational-databases/system-stored-procedures/sp-getapplock-transact-sql)

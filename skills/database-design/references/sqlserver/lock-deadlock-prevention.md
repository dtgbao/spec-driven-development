---
title: Prevent Deadlocks with Consistent Lock Ordering
impact: MEDIUM-HIGH
impactDescription: Fewer transactions that SQL Server stops
tags: deadlocks, locking, transactions, retry, read-committed-snapshot
---

## Prevent Deadlocks with Consistent Lock Ordering

Two transactions that lock the same rows in a different order stop each other. Two that read a row and then change it also do, so take an update lock at the read.

**Incorrect (two orders):**

```sql
-- session A: update accounts 1, then 2
-- session B: update accounts 2, then 1
```

**Correct (lock the first key first, with an update lock):**

```sql
set xact_abort on;
begin transaction;
declare @a decimal(12, 2), @b decimal(12, 2);
select @a = balance from accounts with (updlock) where id = 1;
select @b = balance from accounts with (updlock) where id = 2;
update accounts set balance = balance - 100 where id = 1;
update accounts set balance = balance + 100 where id = 2;
commit;
```

By default, readers also wait for writers. `read_committed_snapshot` stops this. It is on in Azure SQL and off on a server:

```sql
alter database current set read_committed_snapshot on with rollback immediate;
```

A deadlock can still occur. Error 1205 rolls back the transaction, so run all of it again.

Reference: [Deadlocks guide](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-deadlocks-guide)

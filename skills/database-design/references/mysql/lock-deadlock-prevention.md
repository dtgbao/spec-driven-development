---
title: Prevent Deadlocks with Consistent Lock Ordering
impact: MEDIUM-HIGH
impactDescription: Fewer transactions that MySQL stops
tags: deadlocks, locking, transactions, retry, gap-locks
---

## Prevent Deadlocks with Consistent Lock Ordering

Two transactions that lock the same rows in a different order stop each other. The default level, `REPEATABLE READ`, also locks the gaps between rows.

**Incorrect (two orders):**

```sql
-- session A: update accounts 1, then 2
-- session B: update accounts 2, then 1
```

**Correct (lock the rows in the order of the key):**

```sql
start transaction;
select id from accounts where id in (1, 2) order by id for update;
update accounts set balance = balance - 100 where id = 1;
update accounts set balance = balance + 100 where id = 2;
commit;
```

A deadlock can still occur. MySQL then rolls back one full transaction with error 1213, so run all of it again.

Reference: [Deadlocks in InnoDB](https://dev.mysql.com/doc/refman/8.4/en/innodb-deadlocks.html)

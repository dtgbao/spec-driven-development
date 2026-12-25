---
title: Prevent Deadlocks with Consistent Lock Ordering
impact: MEDIUM-HIGH
impactDescription: Fewer statements that Oracle stops
tags: deadlocks, locking, transactions, retry
---

## Prevent Deadlocks with Consistent Lock Ordering

Two transactions that lock the same rows in a different order stop each other. A foreign key with no index is another frequent cause.

**Incorrect (two orders):**

```sql
-- session A: update accounts 1, then 2
-- session B: update accounts 2, then 1
```

**Correct (lock the rows in the order of the key):**

```sql
select id from accounts where id in (1, 2) order by id for update;
update accounts set balance = balance - 100 where id = 1;
update accounts set balance = balance + 100 where id = 2;
commit;
```

With a deadlock, Oracle rolls back only one statement (`ORA-00060`), and the other locks stay. So the app must roll back the transaction, and then run all of it again.

Reference: [Data concurrency](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/data-concurrency-and-consistency.html)

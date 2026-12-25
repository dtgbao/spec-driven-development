---
title: Keep Transactions Short to Reduce Lock Contention
impact: MEDIUM-HIGH
impactDescription: Locks for milliseconds, not for seconds
tags: transactions, locking, contention, undo
---

## Keep Transactions Short to Reduce Lock Contention

A transaction keeps its locks to its end. Call other systems before or after it, never in it. A reader never waits for a writer in Oracle.

**Incorrect (a call to a payment service in the transaction):**

```sql
select * from orders where id = 1 for update;
-- the app calls the payment service: 2 to 5 seconds
update orders set status = 'paid' where id = 1;
commit;
```

**Correct (one short update that checks the state):**

```sql
-- the app calls the payment service first
update orders set status = 'paid' where id = 1 and status = 'open';
-- 0 rows: another request was faster
commit;
```

By default, `for update` waits with no limit. Add `wait 5` or `nowait`:

```sql
select * from orders where id = 1 for update wait 5;
rollback;
```

Reference: [Data concurrency](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/data-concurrency-and-consistency.html)

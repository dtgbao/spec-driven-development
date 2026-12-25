---
title: Keep Transactions Short to Reduce Lock Contention
impact: MEDIUM-HIGH
impactDescription: Locks for milliseconds, not for seconds
tags: transactions, locking, contention, performance
---

## Keep Transactions Short to Reduce Lock Contention

A transaction keeps its locks to its end. Call other systems before or after it, never in it.

**Incorrect (a call to a payment service in the transaction):**

```sql
start transaction;
select * from orders where id = 1 for update;
-- the app calls the payment service: 2 to 5 seconds
update orders set status = 'paid' where id = 1;
commit;
```

**Correct (one short update that checks the state):**

```sql
-- the app calls the payment service first
update orders set status = 'paid' where id = 1 and status = 'open';
select row_count();  -- 0: another request was faster
```

`max_execution_time` stops a long `SELECT`. It does not stop a write:

```sql
set session max_execution_time = 5000;  -- milliseconds
```

Reference: [Optimizing InnoDB Transaction Management](https://dev.mysql.com/doc/refman/8.4/en/optimizing-innodb-transaction-management.html)

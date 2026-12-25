---
title: Keep Transactions Short to Reduce Lock Contention
impact: MEDIUM-HIGH
impactDescription: Locks for milliseconds, not for seconds
tags: transactions, locking, contention, lock-escalation
---

## Keep Transactions Short to Reduce Lock Contention

A transaction keeps its locks to its end. Also, a statement with about 5,000 locks on one table can lock the full table.

**Incorrect (one delete of all old rows):**

```sql
delete from events where created_at < '2027-01-01';  -- can lock the full table
```

**Correct (small batches):**

```sql
declare @rows int = 1;
while @rows > 0
begin
  delete top (2000) from events where created_at < '2027-01-01';
  set @rows = @@rowcount;
end;
```

Call other systems before the transaction, never in it. Then change the row only if its state is still correct:

```sql
update orders set status = 'paid' where id = 1 and status = 'open';
select @@rowcount;  -- 0: another request was faster
```

Reference: [Locking and row versioning guide](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-transaction-locking-and-row-versioning-guide)

---
title: End Open Transactions After a Client Timeout
impact: HIGH
impactDescription: No locks from a request that is gone
tags: connections, timeout, idle, xact-abort, transactions
---

## End Open Transactions After a Client Timeout

SQL Server has no timeout for an idle transaction. A client timeout stops the query, but the transaction can stay open and keep its locks.

**Incorrect (after a timeout, the transaction stays open):**

```sql
begin transaction;
update orders set status = 'paid' where id = 1;
-- the client has a timeout here, and the locks stay
```

**Correct (each error and each timeout rolls back):**

```sql
set xact_abort on;
set lock_timeout 5000;  -- milliseconds
begin transaction;
update orders set status = 'paid' where id = 1;
commit;
```

Find the sessions that sleep with an open transaction:

```sql
select session_id, last_request_end_time, open_transaction_count
from sys.dm_exec_sessions
where status = 'sleeping' and open_transaction_count > 0;
```

Reference: [SET XACT_ABORT](https://learn.microsoft.com/en-us/sql/t-sql/statements/set-xact-abort-transact-sql)

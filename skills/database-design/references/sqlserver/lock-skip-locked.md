---
title: Use READPAST for Non-Blocking Queue Processing
impact: MEDIUM-HIGH
impactDescription: Workers do not wait for each other
tags: readpast, queue, workers, concurrency
---

## Use READPAST for Non-Blocking Queue Processing

`readpast` jumps over locked rows. `updlock` keeps the row for this worker. One `update` with `output` claims the job and returns it.

**Incorrect (each worker waits for the same row):**

```sql
begin transaction;
select top (1) id from jobs with (updlock) where status = 'ready' order by run_at;
commit;
```

**Correct (each worker takes the next free row):**

```sql
create index jobs_ready_idx on jobs (status, run_at, id);
go
with next_job as (
  select top (1) id, status from jobs with (rowlock, updlock, readpast, readcommittedlock)
  where status = 'ready' and run_at <= sysutcdatetime()
  order by run_at, id
)
update next_job set status = 'running' output inserted.id;
```

The index must serve the filter and the order. If not, SQL Server locks more rows than one.

Reference: [Table hints](https://learn.microsoft.com/en-us/sql/t-sql/queries/hints-transact-sql-table)

---
title: Use SKIP LOCKED for Non-Blocking Queue Processing
impact: MEDIUM-HIGH
impactDescription: Workers do not wait for each other
tags: skip-locked, queue, workers, concurrency
---

## Use SKIP LOCKED for Non-Blocking Queue Processing

Claim a job through a cursor with `skip locked`: each `fetch` locks one free row. Oracle selects `rownum = 1` before it looks at the locks, so it can return no row while other jobs are free.

**Incorrect (no row, because the first job has a lock):**

```sql
select id from jobs where status = 'ready' and rownum = 1 for update skip locked;
```

**Correct (each worker takes the next free row):**

```sql
create index jobs_ready_idx on jobs (status, run_at, id);

declare
  cursor ready is
    select id from jobs
    where status = 'ready' and run_at <= sys_extract_utc(systimestamp)
    order by run_at, id
    for update skip locked;
  job_id jobs.id%type;
begin
  open ready;
  fetch ready into job_id;
  update jobs set status = 'running' where id = job_id;
  close ready;
  commit;
end;
/
```

For a queue with a delay, retries and many consumers, Oracle has Transactional Event Queues in each edition.

Reference: [SELECT](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/SELECT.html)

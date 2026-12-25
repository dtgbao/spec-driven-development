---
title: Use SKIP LOCKED for Non-Blocking Queue Processing
impact: MEDIUM-HIGH
impactDescription: Workers do not wait for each other
tags: skip-locked, queue, workers, concurrency
---

## Use SKIP LOCKED for Non-Blocking Queue Processing

`UPDATE` returns no row in MySQL. So claim a job in two statements of one transaction. An index must serve the filter and the order, because InnoDB locks each row that it reads.

**Incorrect (each worker waits for the same row):**

```sql
start transaction;
select id from jobs where status = 'ready' order by run_at limit 1 for update;
```

**Correct (each worker takes the next free row):**

```sql
create index jobs_ready_idx on jobs (status, run_at, id);

start transaction;
select id into @id from jobs
where status = 'ready' and run_at <= utc_timestamp(6)
order by run_at, id limit 1
for update skip locked;
update jobs set status = 'running' where id = @id;
commit;
```

Set `@id` to null before the claim, because an empty result does not change it.

Reference: [Locking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)

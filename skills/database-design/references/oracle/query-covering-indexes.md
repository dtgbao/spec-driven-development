---
title: Put All Columns of a Frequent Query in the Index
impact: MEDIUM-HIGH
impactDescription: No access to the table
tags: indexes, covering-index, index-only, query-optimization
---

## Put All Columns of a Frequent Query in the Index

Oracle has no `INCLUDE`. An index with all columns of the query lets Oracle read only the index. Put the columns that the query only reads last.

**Incorrect (`TABLE ACCESS BY INDEX ROWID` for each row):**

```sql
create index orders_status_idx on orders (status, created_at);

select created_at, total from orders where status = 'open';
```

**Correct (all columns are in the index):**

```sql
create index orders_status_created_total_idx on orders (status, created_at, total);

select created_at, total from orders where status = 'open';
```

Do this only for a frequent query, because each column makes the index larger.

Reference: [CREATE INDEX](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/CREATE-INDEX.html)

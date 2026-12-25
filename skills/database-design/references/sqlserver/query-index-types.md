---
title: Choose the Right Index Type for Your Data
impact: HIGH
impactDescription: An index that agrees with the work
tags: indexes, columnstore, clustered-index, full-text
---

## Choose the Right Index Type for Your Data

A rowstore index finds a few rows. A columnstore index reads millions of rows for a report. Text, positions and JSON have their own indexes.

**Incorrect (a report on a rowstore reads all columns):**

```sql
select status, sum(total) from orders group by status;  -- 100 million rows
```

**Correct (a columnstore index for the report):**

```sql
create nonclustered columnstore index orders_report_idx on orders (status, total, created_at);

select status, sum(total) from orders group by status;
```

| Work | Index |
|---|---|
| Find rows by a key or a range | Rowstore, the default |
| Totals over many rows | Columnstore |
| Words in a text | Full-text |
| Positions and areas | Spatial |
| Values in JSON | A computed column, or a JSON index from 2025 |

Reference: [Columnstore indexes](https://learn.microsoft.com/en-us/sql/relational-databases/indexes/columnstore-indexes-overview)

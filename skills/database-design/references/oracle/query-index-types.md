---
title: Choose the Right Index Type for Your Data
impact: HIGH
impactDescription: An index that agrees with the work
tags: indexes, bitmap, btree, oracle-text, spatial
---

## Choose the Right Index Type for Your Data

A B-tree is correct for most tables. A bitmap index is for a report database: one write locks many rows that have the same value.

**Incorrect (a bitmap index on a table with many writers):**

```sql
create bitmap index orders_status_bix on orders (status);  -- writers wait for each other
```

**Correct (a B-tree for an app with many writers):**

```sql
create index orders_status_idx on orders (status, created_at);
```

| Work | Index |
|---|---|
| Find rows by a key or a range | B-tree, the default |
| Reports on columns with few values, and few writers | Bitmap. **Edition**: Enterprise |
| Words in a text | Oracle Text |
| Positions and areas | Spatial |
| Values in JSON | A function-based index, or a JSON search index |

Reference: [Indexes](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/indexes-and-index-organized-tables.html)

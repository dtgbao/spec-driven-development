---
title: Batch INSERT Statements for Bulk Data
impact: MEDIUM
impactDescription: One round trip for many rows
tags: batch, insert, bulk, array-binding, performance
---

## Batch INSERT Statements for Bulk Data

One statement for each row costs one round trip. Use the array binding of the driver: `executemany` in Python, `addBatch` in JDBC. It works in all versions.

**Incorrect (one round trip and one commit for each row):**

```sql
insert into events (user_id, action) values (1, 'click');
commit;
insert into events (user_id, action) values (1, 'view');
commit;
```

**Correct (many rows, one commit):**

```sql
insert into events (user_id, action) values
  (1, 'click'),
  (1, 'view'),
  (2, 'click');  -- many rows in VALUES: from version 23
commit;
```

In PL/SQL, use `forall`. For a large load, `insert /*+ append */ … select` writes above the old data, but it locks the table until the commit.

Reference: [INSERT](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/INSERT.html)

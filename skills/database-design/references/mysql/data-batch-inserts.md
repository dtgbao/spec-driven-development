---
title: Batch INSERT Statements for Bulk Data
impact: MEDIUM
impactDescription: One round trip for many rows
tags: batch, insert, bulk, load-data, performance
---

## Batch INSERT Statements for Bulk Data

One statement for each row costs one round trip and one commit. Send many rows in one statement.

**Incorrect (one commit for each row):**

```sql
insert into events (user_id, action) values (1, 'click');
insert into events (user_id, action) values (1, 'view');
```

**Correct (many rows in one statement):**

```sql
insert into events (user_id, action) values
  (1, 'click'),
  (1, 'view'),
  (2, 'click');
```

The size of one statement must stay below `max_allowed_packet`. For a file, use `LOAD DATA`: it is the fastest way.

Reference: [Bulk Data Loading for InnoDB Tables](https://dev.mysql.com/doc/refman/8.4/en/optimizing-innodb-bulk-data-loading.html)

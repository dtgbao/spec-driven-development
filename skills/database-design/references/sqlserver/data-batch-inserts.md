---
title: Batch INSERT Statements for Bulk Data
impact: MEDIUM
impactDescription: One round trip for many rows
tags: batch, insert, bulk, table-valued-parameter, performance
---

## Batch INSERT Statements for Bulk Data

One statement for each row costs one round trip and one commit. Send many rows together.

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

One `values` list has at most 1,000 rows, and one request has at most 2,100 parameters. For more rows, use a table-valued parameter, or the bulk copy of the driver:

```sql
create type event_rows as table (user_id bigint not null, action varchar(40) not null);
go
create procedure add_events @rows event_rows readonly as
  insert into events (user_id, action) select user_id, action from @rows;
```

Reference: [Table-valued parameters](https://learn.microsoft.com/en-us/sql/relational-databases/tables/use-table-valued-parameters-database-engine)

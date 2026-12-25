---
title: Add Constraints Safely in Migrations
impact: HIGH
impactDescription: No half-done migration, and no surprise lock
tags: constraints, migrations, schema, online-ddl
---

## Add Constraints Safely in Migrations

Each schema change commits, so a rollback does not undo it. Put one change in each migration. Name `algorithm` and `lock`: then MySQL refuses a change that needs a stronger lock. `ADD CONSTRAINT IF NOT EXISTS` does not exist.

**Incorrect (syntax error, and an unknown lock):**

```sql
alter table orders add constraint if not exists orders_total_check check (total >= 0);
```

**Correct (look first, then add):**

```sql
select count(*) from information_schema.table_constraints
where table_schema = database() and table_name = 'orders' and constraint_name = 'orders_total_check';

alter table orders add constraint orders_total_check check (total >= 0);
```

Changes that permit writes at the same time:

```sql
alter table orders add column channel varchar(20) not null default 'web', algorithm = instant;
alter table orders add index orders_channel_idx (channel), algorithm = inplace, lock = none;
```

These copy the table and block writes: a new foreign key while `foreign_key_checks` is on, and a new type for a column. Create the foreign key together with the table.

Reference: [Online DDL Operations](https://dev.mysql.com/doc/refman/8.4/en/innodb-online-ddl-operations.html)

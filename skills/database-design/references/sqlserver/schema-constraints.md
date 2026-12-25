---
title: Add Constraints Safely in Migrations
impact: HIGH
impactDescription: No half-done migration, and a short lock
tags: constraints, migrations, schema, nocheck, online-index
---

## Add Constraints Safely in Migrations

A schema change can roll back, so put the migration in one transaction. `ADD CONSTRAINT IF NOT EXISTS` does not exist. A constraint `with nocheck` has a short lock, but the optimizer ignores it until you check the old rows.

**Incorrect (a long lock on a large table):**

```sql
alter table orders add constraint orders_customer_fk foreign key (customer_id) references customers (id);
```

**Correct (add it with a short lock, then check the old rows):**

```sql
set xact_abort on;
set lock_timeout 5000;
if object_id('orders_customer_fk', 'F') is null
  alter table orders with nocheck add constraint orders_customer_fk
    foreign key (customer_id) references customers (id);
go
alter table orders with check check constraint orders_customer_fk;
go
select name from sys.foreign_keys where is_not_trusted = 1;  -- no row
```

**Edition**: `with (online = on)` for an index, and a fast new `not null` column with a default, need Enterprise or Azure SQL. On Standard, they can block a large table.

Reference: [ALTER TABLE](https://learn.microsoft.com/en-us/sql/t-sql/statements/alter-table-transact-sql)

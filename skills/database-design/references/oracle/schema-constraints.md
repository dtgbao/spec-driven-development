---
title: Add Constraints Safely in Migrations
impact: HIGH
impactDescription: No half-done migration, and a short lock
tags: constraints, migrations, schema, novalidate, online
---

## Add Constraints Safely in Migrations

Each schema change commits before and after itself, so a rollback does not undo it. Put one change in each migration. `ADD CONSTRAINT IF NOT EXISTS` does not exist, so look first.

**Incorrect (a long lock on a large table):**

```sql
alter table orders add constraint orders_customer_fk foreign key (customer_id) references customers (id);
```

**Correct (add it with a short lock, then check the old rows):**

```sql
alter session set ddl_lock_timeout = 5;  -- seconds

select count(*) from user_constraints where constraint_name = 'ORDERS_CUSTOMER_FK';

alter table orders add constraint orders_customer_fk
  foreign key (customer_id) references customers (id) enable novalidate;
alter table orders modify constraint orders_customer_fk validate;
```

The second step permits writes. **Edition**: `create index … online` needs Enterprise. On Standard Edition 2, plan a time with no writes.

Reference: [Constraints](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/constraint.html)

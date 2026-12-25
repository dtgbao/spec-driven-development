---
title: Choose Appropriate Data Types
impact: HIGH
impactDescription: Correct values, and smaller indexes
tags: data-types, schema, storage, collation
---

## Choose Appropriate Data Types

The correct type keeps bad values out. Four types of MySQL differ from other engines: `datetime`, `timestamp`, `boolean` and `text`.

**Incorrect (values that overflow, end or lose their meaning):**

```sql
create table bad_payments (
  id int auto_increment primary key,  -- ends at 2.1 billion
  paid_at timestamp,                  -- ends in 2038
  is_final varchar(5),                -- text for a boolean
  amount float                        -- not exact
);
```

**Correct (exact types, and a time in UTC):**

```sql
create table payments (
  id bigint unsigned auto_increment primary key,
  paid_at datetime(6) not null default (utc_timestamp(6)),
  is_final boolean not null default false check (is_final in (0, 1)),
  amount decimal(12, 2) not null,
  code varchar(40) collate utf8mb4_0900_as_cs not null unique
);
```

- `datetime` has no zone, so save UTC in it.
- `boolean` is a `tinyint`. Without the check it also takes 2.
- The default collation ignores case and accents, also in a unique index. Set `utf8mb4_0900_as_cs` for a value that must match exactly.
- An index on `text` needs a length for the prefix. Use `varchar(n)` for a column that you filter.

Reference: [The DATE, DATETIME, and TIMESTAMP Types](https://dev.mysql.com/doc/refman/8.4/en/datetime.html)

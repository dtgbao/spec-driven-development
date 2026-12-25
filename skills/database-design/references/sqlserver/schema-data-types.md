---
title: Choose Appropriate Data Types
impact: HIGH
impactDescription: Correct values, and smaller indexes
tags: data-types, schema, storage, unicode
---

## Choose Appropriate Data Types

The correct type keeps bad values out. `datetime`, `float` and `nvarchar(max)` are frequent errors.

**Incorrect (old, inexact or too large types):**

```sql
create table bad_payments (
  id int identity primary key,  -- ends at 2.1 billion
  paid_at datetime,             -- not exact to the millisecond, no zone
  is_final varchar(5),          -- text for a boolean
  amount float,                 -- not exact
  code nvarchar(max)            -- not possible as an index key
);
```

**Correct (exact types, and a time in UTC):**

```sql
create table payments (
  id bigint identity primary key,
  paid_at datetime2(3) not null default sysutcdatetime(),
  is_final bit not null default 0,
  amount decimal(12, 2) not null,
  code varchar(40) not null unique,
  payer_name nvarchar(200) not null
);
```

- Use `datetimeoffset` if the zone is part of the data.
- Use `nvarchar` for text of people, and `varchar` for codes.
- The type `json` exists from 2025. Before that, use `nvarchar(max)` with `check (isjson(body) = 1)`.
- The collation decides if a unique index ignores case. The usual default ignores it.

Reference: [Data types](https://learn.microsoft.com/en-us/sql/t-sql/data-types/data-types-transact-sql)

---
title: Choose Appropriate Data Types
impact: HIGH
impactDescription: Correct values, and no surprise with null
tags: data-types, schema, varchar2, null, timestamp
---

## Choose Appropriate Data Types

Three things differ from other engines: an empty text is null, `date` has a time, and the length of a `varchar2` can be in bytes.

**Incorrect (wrong lengths, text for a time, and a value that is not exact):**

```sql
create table bad_payments (
  id number primary key,
  paid_at varchar2(30),        -- text for a time
  amount binary_double,        -- not exact
  payer_name varchar2(50)      -- 50 bytes: about 16 Chinese characters
);
```

**Correct (exact types, and a time in UTC):**

```sql
create table payments (
  id number(19) generated always as identity primary key,
  paid_at timestamp default sys_extract_utc(systimestamp) not null,
  is_final number(1) default 0 not null check (is_final in (0, 1)),
  amount number(12, 2) not null,
  code varchar2(40 char) not null unique,
  payer_name varchar2(200 char) not null
);
```

- `not null` also refuses an empty text. So do not save an empty text with a meaning.
- `boolean` exists from version 23. Before that, use `number(1)` with a check.
- `timestamp with time zone` cannot be in a primary key. Use a `timestamp` in UTC there.
- Use `clob` only for a text above 4,000 bytes, because you cannot index it directly.

Reference: [Data types](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/Data-Types.html)

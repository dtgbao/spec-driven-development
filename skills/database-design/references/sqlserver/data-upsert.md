---
title: Lock the Key for Insert-or-Update
impact: MEDIUM
impactDescription: No duplicate key error between two requests
tags: upsert, merge, holdlock, race-condition
---

## Lock the Key for Insert-or-Update

SQL Server has no `ON CONFLICT`. Update first, and lock the range of the key. Then insert if no row changed.

**Incorrect (two requests both find nothing):**

```sql
if not exists (select 1 from settings where user_id = 1 and name = 'theme')
  insert into settings (user_id, name, value) values (1, 'theme', N'dark');
```

**Correct (the second request waits for the first one):**

```sql
set xact_abort on;
begin transaction;
update settings with (updlock, serializable) set value = N'dark'
where user_id = 1 and name = 'theme';
if @@rowcount = 0
  insert into settings (user_id, name, value) values (1, 'theme', N'dark');
commit;
```

A `merge` has the same problem unless you write `merge settings with (holdlock) as s`.

Reference: [MERGE](https://learn.microsoft.com/en-us/sql/t-sql/statements/merge-transact-sql)

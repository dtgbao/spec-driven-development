---
title: Use ON DUPLICATE KEY UPDATE for Insert-or-Update
impact: MEDIUM
impactDescription: No duplicate key error between two requests
tags: upsert, on-duplicate-key, insert, race-condition
---

## Use ON DUPLICATE KEY UPDATE for Insert-or-Update

`ON DUPLICATE KEY UPDATE` is one atomic statement. You cannot name the key: it reacts to each unique index of the table.

**Incorrect (two requests both find nothing):**

```sql
select value from settings where user_id = 1 and name = 'theme';
insert into settings (user_id, name, value) values (1, 'theme', 'dark');
```

**Correct (one statement):**

```sql
insert into settings (user_id, name, value) values (1, 'theme', 'dark') as new
on duplicate key update value = new.value;
```

- Do not use it on a table with two unique indexes, because it can change the wrong row. Insert, catch error 1062, then update.
- Do not use `REPLACE`: it deletes the old row, and `ON DELETE CASCADE` deletes its children.
- `INSERT IGNORE` also hides other errors.

Reference: [INSERT ... ON DUPLICATE KEY UPDATE](https://dev.mysql.com/doc/refman/8.4/en/insert-on-duplicate.html)

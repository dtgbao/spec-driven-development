---
title: Use MERGE and Retry for Insert-or-Update
impact: MEDIUM
impactDescription: No lost request when two are at the same time
tags: upsert, merge, retry, race-condition
---

## Use MERGE and Retry for Insert-or-Update

`merge` updates or inserts in one statement. Two sessions can both find no row. Then the second one fails with `ORA-00001`, so the app must run it again.

**Incorrect (two requests both find nothing):**

```sql
select value from settings where user_id = 1 and name = 'theme';
insert into settings (user_id, name, value) values (1, 'theme', 'dark');
```

**Correct (one statement, and a retry after ORA-00001):**

```sql
merge into settings s
using (select 1 as user_id, 'theme' as name, 'dark' as value from dual) n
on (s.user_id = n.user_id and s.name = n.name)
when matched then update set s.value = n.value
when not matched then insert (user_id, name, value) values (n.user_id, n.name, n.value);
commit;
```

The unique key on `(user_id, name)` is necessary. Without it, two sessions make two rows and no error.

Reference: [MERGE](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/MERGE.html)

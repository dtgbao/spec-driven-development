---
title: Set Appropriate Connection Limits
impact: CRITICAL
impactDescription: No memory failure under load
tags: connections, max-connections, memory, limits
---

## Set Appropriate Connection Limits

The default of `max_connections` is 151. Each connection can also take its own sort and join buffers. So a large limit can use more memory than the server has.

**Incorrect (a large limit with no calculation):**

```sql
set global max_connections = 5000;
```

**Correct (a limit from the real use, and a limit for the app user):**

```sql
show status like 'Max_used_connections';

set persist max_connections = 300;

create user if not exists 'shop'@'%' identified by 'Change-me-1' with max_user_connections 200;
```

Keep some connections free for the administrator and the migrations.

Reference: [Too Many Connections](https://dev.mysql.com/doc/refman/8.4/en/too-many-connections.html)

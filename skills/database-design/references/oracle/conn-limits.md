---
title: Set Appropriate Connection Limits
impact: CRITICAL
impactDescription: No refused connection under load
tags: connections, processes, sessions, limits
---

## Set Appropriate Connection Limits

The parameter `processes` limits the connections. Each connection also uses memory of the server. The sum of all pools must stay below the limit.

**Incorrect (a large limit with no calculation):**

```sql
alter system set processes = 10000 scope = spfile;  -- needs a restart
```

**Correct (compare the limit with the real use):**

```sql
select resource_name, current_utilization, max_utilization, limit_value
from v$resource_limit
where resource_name in ('processes', 'sessions');
```

`max_utilization` near `limit_value`: make the pools smaller first, then the limit larger.

Reference: [PROCESSES](https://docs.oracle.com/en/database/oracle/oracle-database/26/refrn/PROCESSES.html)

---
title: Optimize Security Policies for Performance
impact: HIGH
impactDescription: An index seek for each tenant
tags: rls, performance, security, inline-function
---

## Optimize Security Policies for Performance

SQL Server adds the function of the policy to each query. Use an inline function with no other table, and start the indexes with the tenant.

**Incorrect (the policy joins a table for each row):**

```sql
create table members (user_id bigint, tenant_id bigint);
go
create function dbo.is_member (@tenant_id bigint) returns table with schemabinding as
  return select 1 as ok from dbo.members m
  where m.tenant_id = @tenant_id and m.user_id = cast(session_context(N'user_id') as bigint);
```

**Correct (the app finds the tenant one time, and the policy only compares):**

```sql
create function dbo.same_tenant (@tenant_id bigint) returns table with schemabinding as
  return select 1 as ok where @tenant_id = cast(session_context(N'tenant_id') as bigint);
go
create index customers_tenant_name_idx on customers (tenant_id, name);
```

A conversion of the column stops the seek. So convert the context value, not the column.

Reference: [Row-level security](https://learn.microsoft.com/en-us/sql/relational-databases/security/row-level-security)

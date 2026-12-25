---
title: Enable Row Level Security for Multi-Tenant Data
impact: CRITICAL
impactDescription: The database keeps the tenants apart
tags: rls, row-level-security, multi-tenant, security
---

## Enable Row Level Security for Multi-Tenant Data

With a filter only in the app, one forgotten `where` shows the data of another tenant. A security policy filters each query. The filter hides rows, and the block refuses a write to another tenant.

**Incorrect (the app must not forget the filter):**

```sql
select * from customers where tenant_id = 7;
select * from customers;  -- a bug shows all tenants
```

**Correct (a policy with a filter and a block):**

```sql
create function dbo.same_tenant (@tenant_id bigint) returns table with schemabinding as
  return select 1 as ok where @tenant_id = cast(session_context(N'tenant_id') as bigint);
go
create security policy customers_tenant
  add filter predicate dbo.same_tenant(tenant_id) on dbo.customers,
  add block predicate dbo.same_tenant(tenant_id) on dbo.customers;
go
exec sp_set_session_context N'tenant_id', 7;  -- at the start of each request
select * from customers;  -- only tenant 7
```

The policy is also valid for `db_owner`. A unique index and a foreign key ignore it, so an error can show that a value exists. All editions have it from 2016 SP1.

Reference: [Row-level security](https://learn.microsoft.com/en-us/sql/relational-databases/security/row-level-security)

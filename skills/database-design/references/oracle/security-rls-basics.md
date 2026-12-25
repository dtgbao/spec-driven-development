---
title: Use Virtual Private Database for Multi-Tenant Data
impact: CRITICAL
impactDescription: The database keeps the tenants apart
tags: vpd, row-level-security, multi-tenant, security
---

## Use Virtual Private Database for Multi-Tenant Data

With a filter only in the app, one forgotten `where` shows the data of another tenant. Virtual Private Database (VPD) adds a filter to each query. **Edition**: Free and Enterprise have it, Standard Edition 2 does not.

**Incorrect (the app must not forget the filter):**

```sql
select * from customers where tenant_id = 7;
select * from customers;  -- a bug shows all tenants
```

**Correct (a policy with a filter, also for writes):**

```sql
create function same_tenant (schema_name varchar2, table_name varchar2) return varchar2 as
begin
  return 'tenant_id = to_number(sys_context(''userenv'', ''client_identifier''))';
end;
/
begin
  dbms_rls.add_policy(object_name => 'customers', policy_name => 'customers_tenant',
    policy_function => 'same_tenant', update_check => true);
end;
/
exec dbms_session.set_identifier('7')
select * from customers;
```

- Set the tenant at the start of each request, because a pool shares the connection.
- `sys` and a user with `exempt access policy` see all rows.
- Each user can change the client identifier. If users can run their own SQL, use an application context that only one package sets.
- On Standard Edition 2, use one schema for each tenant, or filter in one place of the app.

Reference: [Virtual Private Database](https://docs.oracle.com/en/database/oracle/oracle-database/26/dbseg/using-oracle-vpd-to-control-data-access.html)

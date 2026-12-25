---
title: Optimize VPD Policies for Performance
impact: HIGH
impactDescription: One plan, and an index range for each tenant
tags: vpd, performance, security, policy-type
---

## Optimize VPD Policies for Performance

By default, Oracle runs the policy function for each statement. A static policy keeps its text in memory. The text must have `sys_context`, not the value, so that all tenants share one plan.

**Incorrect (a value in the text: a new plan for each tenant):**

```sql
create function tenant_value (schema_name varchar2, table_name varchar2) return varchar2 as
begin
  return 'tenant_id = ' || sys_context('userenv', 'client_identifier');
end;
/
```

**Correct (a static policy, and an index that starts with the tenant):**

```sql
create function same_tenant (schema_name varchar2, table_name varchar2) return varchar2 as
begin
  return 'tenant_id = to_number(sys_context(''userenv'', ''client_identifier''))';
end;
/
begin
  dbms_rls.add_policy(object_name => 'customers', policy_name => 'customers_tenant',
    policy_function => 'same_tenant', update_check => true, policy_type => dbms_rls.shared_static);
end;
/
create index customers_tenant_name_idx on customers (tenant_id, name);
```

`shared_static` lets many tables use the text of one function. Use a static type only if the text is always the same.

Reference: [Virtual Private Database](https://docs.oracle.com/en/database/oracle/oracle-database/26/dbseg/using-oracle-vpd-to-control-data-access.html)

---
title: Apply Principle of Least Privilege
impact: MEDIUM
impactDescription: Less damage from an SQL injection, and a clear tenant limit
tags: privileges, security, grants, roles, tenants
---

## Apply Principle of Least Privilege

Give the app only the rights that it needs. MySQL gives rights on a database, a table or a column. It has no rights on a row, so the app must limit the tenant.

**Incorrect (the app can do everything):**

```sql
grant all privileges on *.* to 'shop'@'%';
```

**Correct (a role with the rights of the app):**

```sql
create role if not exists shop_writer;
grant select, insert, update on orders to shop_writer;
grant select on products to shop_writer;

create user if not exists 'shop'@'%' identified by 'Change-me-1';
grant shop_writer to 'shop'@'%';
set default role shop_writer to 'shop'@'%';
```

**Tenants**: add `tenant_id` to each query in one place of the code. A foreign key with the tenant keeps a child in the tenant of its parent:

```sql
alter table customers add unique key customers_tenant_key (tenant_id, id);

create table notes (
  id bigint unsigned auto_increment primary key,
  tenant_id bigint unsigned not null,
  customer_id bigint unsigned not null,
  foreign key (tenant_id, customer_id) references customers (tenant_id, id)
);
```

For a strict limit, use one database and one user for each tenant.

Reference: [GRANT](https://dev.mysql.com/doc/refman/8.4/en/grant.html)

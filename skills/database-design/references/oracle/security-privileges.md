---
title: Apply Principle of Least Privilege
impact: MEDIUM
impactDescription: Less damage from an SQL injection
tags: privileges, security, grants, roles, schemas
---

## Apply Principle of Least Privilege

The owner of a schema can change and drop its tables. So the app connects as a different user, with rights only on the tables that it needs.

**Incorrect (the app has all rights):**

```sql
create user bad_app no authentication;
grant dba to bad_app;
```

**Correct (one schema owns the tables, another user is the app):**

```sql
create role shop_writer;
grant select, insert, update on orders to shop_writer;
grant select on products to shop_writer;

create user shop_app no authentication;  -- for a real app: identified by a password or a token
grant create session, shop_writer to shop_app;
```

The app then writes the name of the owner before the table, or sets `current_schema` when it connects.

Reference: [Privileges and roles](https://docs.oracle.com/en/database/oracle/oracle-database/26/dbseg/configuring-privilege-and-role-authorization.html)

---
title: Apply Principle of Least Privilege
impact: MEDIUM
impactDescription: Less damage from an SQL injection
tags: privileges, security, grants, roles, schemas
---

## Apply Principle of Least Privilege

The app needs only some rights on its own tables. `db_owner` can drop each table, and it can turn off a security policy.

**Incorrect (the app owns the database):**

```sql
create user bad_app without login;
alter role db_owner add member bad_app;
```

**Correct (a role with the rights of the app):**

```sql
create role shop_writer;
grant select, insert, update on orders to shop_writer;
grant select on products to shop_writer;

create user shop_app without login;  -- for a real app: a login or a managed identity
alter role shop_writer add member shop_app;
```

Do not use `sa`. The migrations use a different user.

Reference: [GRANT object permissions](https://learn.microsoft.com/en-us/sql/t-sql/statements/grant-object-permissions-transact-sql)

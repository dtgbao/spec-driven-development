---
title: Use Bind Variables and Close the Cursors
impact: HIGH
impactDescription: One plan for all values, and no SQL injection
tags: bind-variables, cursors, shared-pool, connection-pooling
---

## Use Bind Variables and Close the Cursors

Oracle saves a plan for each text of a query. A value in the text makes a new plan each time. This is a frequent problem of a busy server. All sessions share the plan of a text with bind variables.

**Incorrect (a new plan for each customer):**

```sql
select id from orders where customer_id = 1;
select id from orders where customer_id = 2;
```

**Correct (one plan):**

```sql
variable customer_id number
exec :customer_id := 1
select id from orders where customer_id = :customer_id;
```

A statement that the app does not close keeps its cursor. After `open_cursors` of them, the session gets `ORA-01000`. Use the statement cache of the driver, with a size below this limit.

Reference: [SQL processing](https://docs.oracle.com/en/database/oracle/oracle-database/26/tgsql/improving-rwp-cursor-sharing.html)

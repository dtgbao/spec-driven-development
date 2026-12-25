---
title: Eliminate N+1 Queries with Batch Loading
impact: MEDIUM-HIGH
impactDescription: One query in place of one for each row
tags: n-plus-one, batch, performance, queries
---

## Eliminate N+1 Queries with Batch Loading

A query in a loop makes one round trip for each item. Use a join, or send all IDs in one parameter. An `in` list had a limit of 1,000 values before version 23.

**Incorrect (one query for each customer):**

```sql
select id from customers;
select * from orders where customer_id = 1;
select * from orders where customer_id = 2;
```

**Correct (one query for all customers):**

```sql
select o.*
from orders o
join json_table('[1, 2, 3]', '$[*]' columns (id number path '$')) i on i.id = o.customer_id;

select c.id, c.name, o.id as order_id, o.total
from customers c
left join orders o on o.customer_id = c.id;
```

Also set the fetch size of the driver. The JDBC driver gets only 10 rows in each round trip by default.

Reference: [JSON_TABLE](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/JSON_TABLE.html)

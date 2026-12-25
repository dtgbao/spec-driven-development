---
title: Eliminate N+1 Queries with Batch Loading
impact: MEDIUM-HIGH
impactDescription: One query in place of one for each row
tags: n-plus-one, batch, performance, queries
---

## Eliminate N+1 Queries with Batch Loading

A query in a loop makes one round trip for each item. Use a join, or send all IDs in one parameter.

**Incorrect (one query for each customer):**

```sql
select id from customers;
select * from orders where customer_id = 1;
select * from orders where customer_id = 2;
```

**Correct (one query for all customers):**

```sql
declare @ids nvarchar(max) = N'[1, 2, 3]';  -- one parameter

select o.*
from orders o
join openjson(@ids) with (id bigint '$') i on i.id = o.customer_id;

select c.id, c.name, o.id as order_id, o.total
from customers c
left join orders o on o.customer_id = c.id;
```

A list with one parameter for each ID has a limit of 2,100, and each length makes a new plan.

Reference: [OPENJSON](https://learn.microsoft.com/en-us/sql/t-sql/functions/openjson-transact-sql)

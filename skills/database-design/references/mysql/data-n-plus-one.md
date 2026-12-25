---
title: Eliminate N+1 Queries with Batch Loading
impact: MEDIUM-HIGH
impactDescription: One query in place of one for each row
tags: n-plus-one, batch, performance, queries
---

## Eliminate N+1 Queries with Batch Loading

A query in a loop makes one round trip for each item. MySQL has no array parameter, so use a join or a list.

**Incorrect (one query for each customer):**

```sql
select id from customers;
select * from orders where customer_id = 1;
select * from orders where customer_id = 2;
```

**Correct (one query for all customers):**

```sql
select * from orders where customer_id in (1, 2, 3);

select c.id, c.name, o.id as order_id, o.total
from customers c
left join orders o on o.customer_id = c.id;
```

For one parameter with many IDs, send a JSON array:

```sql
select o.* from orders o
join json_table('[1, 2, 3]', '$[*]' columns (id bigint path '$')) ids on ids.id = o.customer_id;
```

Reference: [JSON_TABLE](https://dev.mysql.com/doc/refman/8.4/en/json-table-functions.html)

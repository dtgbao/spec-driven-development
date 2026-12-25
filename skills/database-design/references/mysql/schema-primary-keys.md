---
title: Select Optimal Primary Key Strategy
impact: HIGH
impactDescription: Smaller indexes, and inserts at the end of the table
tags: primary-key, auto-increment, uuid, clustered-index
---

## Select Optimal Primary Key Strategy

InnoDB stores the rows in the order of the primary key, and each secondary index has a copy of it. So a long or random key makes the table and all its indexes slower.

**Incorrect (a random UUID as text):**

```sql
create table bad_carts (
  id char(36) primary key default (uuid())
);
```

**Correct (a short key, and a UUID in its own index):**

```sql
create table carts (
  id bigint unsigned auto_increment primary key,
  public_id binary(16) not null unique  -- a UUIDv7 that the app makes
);

insert into carts (public_id) values (uuid_to_bin('01941f29-7c00-7000-8000-000000000001'));
select id, bin_to_uuid(public_id) from carts;
```

Give each table a primary key. Without one, InnoDB uses a unique index or a hidden key.

Reference: [Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html)

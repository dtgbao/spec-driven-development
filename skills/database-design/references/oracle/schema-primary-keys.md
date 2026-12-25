---
title: Select Optimal Primary Key Strategy
impact: HIGH
impactDescription: A short key, and inserts at the end of the index
tags: primary-key, identity, uuid, raw, sequence
---

## Select Optimal Primary Key Strategy

Use an identity column. A UUID as text needs 36 bytes in each index. A random one also spreads the inserts over the full index.

**Incorrect (a UUID as text):**

```sql
create table bad_carts (
  id varchar2(36) primary key
);
```

**Correct (a short key, and a UUID in 16 bytes):**

```sql
create table carts (
  id number(19) generated always as identity primary key,
  public_id raw(16) not null unique  -- a UUIDv7 that the app makes
);

insert into carts (public_id) values (hextoraw('01941F297C0070008000000000000001'));
```

The numbers can have gaps, and they are not always in the order of the commits. So sort by a time, not by the key.

Reference: [CREATE TABLE](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/CREATE-TABLE.html)

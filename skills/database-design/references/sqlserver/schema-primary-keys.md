---
title: Select Optimal Primary Key Strategy
impact: HIGH
impactDescription: Smaller indexes, and inserts at the end of the table
tags: primary-key, identity, uniqueidentifier, clustered-index
---

## Select Optimal Primary Key Strategy

The primary key is the clustered index by default, and each other index has a copy of it. A random key spreads the inserts over the full table. A UUIDv7 does not help, because SQL Server sorts a `uniqueidentifier` by its last bytes first.

**Incorrect (a random clustered key):**

```sql
create table bad_carts (
  id uniqueidentifier primary key default newid()
);
```

**Correct (a short key, and a public ID in its own index):**

```sql
create table carts (
  id bigint identity primary key,
  public_id uniqueidentifier not null unique default newid()
);
```

If the key must be a `uniqueidentifier`, use `default newsequentialid()`, or make it `primary key nonclustered`. A person can guess the next `newsequentialid()`, so do not use it as a secret.

Reference: [Index design guide](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-index-design-guide)

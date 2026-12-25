---
title: Do Not Quote Identifiers
impact: MEDIUM
impactDescription: No table that exists but is not found
tags: naming, identifiers, case-sensitivity, schema
---

## Do Not Quote Identifiers

Oracle changes a name without quotes to uppercase. A name with quotes keeps its case, and then each query needs the quotes.

**Incorrect (each query needs the quotes):**

```sql
create table "UserProfile" (id number(19) primary key);

select * from UserProfile;  -- ORA-00942
```

**Correct (snake_case without quotes):**

```sql
create table user_profile (id number(19) primary key);

select * from user_profile;
select * from USER_PROFILE;  -- the same table
```

The dictionary has the name in uppercase:

```sql
select table_name from user_tables where table_name = 'USER_PROFILE';
```

Turn off the quotes in the ORM. Do not use a reserved word such as `order`, `date` or `level` as a name.

Reference: [Database object names](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/Database-Object-Names-and-Qualifiers.html)

---
title: Use Lowercase Table Names
impact: MEDIUM
impactDescription: The same SQL runs on each system
tags: naming, identifiers, case-sensitivity, schema
---

## Use Lowercase Table Names

On Linux, table names are case-sensitive by default. On Windows and macOS they are not. So `Users` and `users` work on the computer of a developer and fail on the server.

**Incorrect (works on macOS, fails on Linux):**

```sql
create table `UserProfile` (id bigint primary key);

select * from userprofile;
```

**Correct (lowercase snake_case):**

```sql
create table user_profile (id bigint unsigned primary key);

select * from user_profile;
```

You can set `lower_case_table_names` only when you create the server. Column names are never case-sensitive.

Reference: [Identifier Case Sensitivity](https://dev.mysql.com/doc/refman/8.4/en/identifier-case-sensitivity.html)

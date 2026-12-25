---
name: database-design
description: "Best practices for SQL databases, with separate rules for PostgreSQL, MySQL, SQL Server and Oracle. Load this skill BEFORE you design, write or change anything in an SQL database: tables, columns and their types, keys, constraints, migrations, indexes, queries, upserts, queues, partitions, connection pools, and the access of users or tenants to rows. Load it also for a slow query, a deadlock, too many connections, or rows that the wrong tenant can see."
license: MIT
---

# Database Design

Each engine has its own folder of rules, because a rule of one engine can be wrong on another one. The rules are in 8 categories, in the order of their impact.

## How to Use

1. **Find the engine, its version and its edition.** Look in the driver, the connection address and the migrations. If a local database runs, ask it.
2. **List the queries** that the change adds or changes, with their filters, their order and their joins. Each index must serve one of them.
3. **List the folder of the engine.** Use only that folder:

   | Engine | Folder | Version query |
   |---|---|---|
   | PostgreSQL, and services that run it | `references/postgres/` | `select version()` |
   | MySQL with InnoDB | `references/mysql/` | `select version()` |
   | SQL Server, Azure SQL | `references/sqlserver/` | `select @@version` |
   | Oracle Database | `references/oracle/` | `select banner_full from v$version` |

4. **Read the rule files that the change touches.** Select them by the prefix and the name. Do not read the full folder.
5. **Keep what the repository has**: its key type, its names and its migration tool. If a rule goes against it, say so and give the reason. Do not change old tables for a rule.

The work is complete when each index names its query. Each choice agrees with a rule file of the engine.

## Rule Categories by Priority

| Priority | Category | Impact | Prefix | Read it for |
|---|---|---|---|---|
| 1 | Query Performance | CRITICAL | `query-` | A new filter, join, sort or index |
| 2 | Connection Management | CRITICAL | `conn-` | A new app, a pool, a serverless function |
| 3 | Security and Row Access | CRITICAL | `security-` | Tenants, users of the database, rights |
| 4 | Schema Design | HIGH | `schema-` | A new table, column, key, constraint or migration |
| 5 | Concurrency and Locking | MEDIUM-HIGH | `lock-` | A queue, a balance, a task for one worker |
| 6 | Data Access Patterns | MEDIUM | `data-` | A list, an import, an insert-or-update |
| 7 | Monitoring and Diagnostics | LOW-MEDIUM | `monitor-` | A slow query |
| 8 | Advanced Features | LOW | `advanced-` | Text search, JSON |

The same rule has the same file name for each engine. Three files have the name of the feature: `monitor-pg-stat-statements`, `monitor-vacuum-analyze` and `advanced-jsonb-indexing` are only for PostgreSQL. The other engines have `monitor-query-statistics`, `monitor-table-statistics` and `advanced-json-indexing`.

## Rules That an Engine Does Not Have

| Engine | No file | Reason |
|---|---|---|
| MySQL | `query-partial-indexes` | No index on a part of the rows. See `query-composite-indexes` |
| MySQL | `security-rls-basics`, `security-rls-performance` | No row-level security. See `security-privileges` |
| SQL Server | `schema-lowercase-identifiers` | The case of a name is usually not important |

Do not take the missing rule from another engine.

## Versions and Editions

A rule can name a version or an **Edition**. Then prove which one the production uses. A free edition can have a feature that the production edition does not have. If you cannot prove it, or if the feature costs more, it is a decision of the user.

## An Engine With No Folder

SQLite, MariaDB and other engines have no folder here. Do not use the answer of another engine.

1. Follow the SQL that the repository has.
2. Read the official docs of that engine, if you have a tool for it.
3. Run each new statement on a local database of that engine.
4. If you can do none of these for a choice, it is a decision of the user.

## Source

`references/postgres/` is a copy of [supabase-postgres-best-practices](https://github.com/supabase/agent-skills/tree/main/skills/supabase-postgres-best-practices) 1.1.1, with corrections in four files. The other folders use its structure. `LICENSE` has the MIT license of Supabase.

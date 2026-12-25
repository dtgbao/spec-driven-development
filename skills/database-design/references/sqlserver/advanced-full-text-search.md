---
title: Use a Full-Text Index for Text Search
impact: MEDIUM
impactDescription: A word search that uses an index
tags: full-text-search, contains, catalog, search
---

## Use a Full-Text Index for Text Search

`LIKE '%word%'` reads all rows. A full-text index finds words and their forms. Full-Text Search is an optional part of the installation, so look for it first.

**Incorrect (reads each row):**

```sql
select * from articles where content like '%database%';
```

**Correct (search with a rank):**

```sql
select fulltextserviceproperty('IsFullTextInstalled');  -- must be 1
go
create fulltext catalog shop_text as default;
create fulltext index on articles (title, content) key index articles_pk;
go
select a.id, a.title, k.rank
from articles a
join containstable(articles, (title, content), 'database') k on k.[key] = a.id
order by k.rank desc;
```

The index needs the name of a unique index with one column. SQL Server fills it after the write, so a new row is not there at once.

Reference: [Full-Text Search](https://learn.microsoft.com/en-us/sql/relational-databases/search/full-text-search)

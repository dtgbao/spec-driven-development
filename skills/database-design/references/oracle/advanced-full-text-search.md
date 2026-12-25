---
title: Use an Oracle Text Index for Text Search
impact: MEDIUM
impactDescription: A word search that uses an index
tags: full-text-search, oracle-text, contains, search
---

## Use an Oracle Text Index for Text Search

`LIKE '%word%'` reads all rows. Oracle Text finds words. It is in all editions, but the database must have it installed.

**Incorrect (reads each row):**

```sql
select * from articles where content like '%database%';
```

**Correct (search with a rank):**

```sql
create search index articles_content_ft on articles (content);  -- from version 21

select id, title, score(1) as rank
from articles
where contains(content, 'database', 1) > 0
order by rank desc;
```

Before version 21, use `indextype is ctxsys.context`. Set `parameters ('sync (on commit)')` if a new row must be there at once.

Reference: [Oracle Text indexes](https://docs.oracle.com/en/database/oracle/oracle-database/26/ccapp/indexing-with-oracle-text.html)

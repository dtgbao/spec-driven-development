---
title: Use a FULLTEXT Index for Text Search
impact: MEDIUM
impactDescription: A word search that uses an index
tags: full-text-search, fulltext, match-against, search
---

## Use a FULLTEXT Index for Text Search

`LIKE '%word%'` reads all rows. A `FULLTEXT` index finds words.

**Incorrect (reads each row):**

```sql
select * from articles where content like '%database%';
```

**Correct (search with a rank):**

```sql
create fulltext index articles_search_ft on articles (title, content);

select id, match (title, content) against ('database') as score
from articles
where match (title, content) against ('database')
order by score desc;
```

- `MATCH` must name the same columns as the index.
- InnoDB ignores words with fewer than 3 characters by default.
- For Chinese, Japanese and Korean, add `with parser ngram`.

Reference: [Full-Text Search Functions](https://dev.mysql.com/doc/refman/8.4/en/fulltext-search.html)

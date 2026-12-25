---
title: Choose the Right Index Type for Your Data
impact: HIGH
impactDescription: An index that the operator can use
tags: indexes, btree, fulltext, spatial, multi-valued
---

## Choose the Right Index Type for Your Data

An InnoDB index is a B-tree, also if you write `USING HASH`. Text search, positions and JSON arrays need their own type.

**Incorrect (a B-tree cannot serve a search in the text):**

```sql
create index articles_title_idx on articles (title);

select * from articles where title like '%index%';
```

**Correct (a full-text index):**

```sql
create fulltext index articles_title_ft on articles (title);

select * from articles where match (title) against ('index');
```

| Data and operator | Index |
|---|---|
| `=`, `<`, `between`, `in`, `like 'a%'` | B-tree, the default |
| Words in a text | `FULLTEXT` |
| Positions and areas | `SPATIAL` on a `NOT NULL` column with an SRID |
| `member of` on a JSON array | A multi-valued index |

Reference: [CREATE INDEX](https://dev.mysql.com/doc/refman/8.4/en/create-index.html)

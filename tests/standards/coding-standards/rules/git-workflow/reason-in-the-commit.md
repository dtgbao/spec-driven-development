---
title: Give the reason for a changed loan rule in the commit message
impact: LOW
---

- The code shows the new rule, but not who asked for it.

**Incorrect (repeats the diff):**

```text
Set MAX_LOANS to 3
```

**Correct (the reason and its source):**

```text
Limit a member to 3 active loans

Staff asked for it, because three members held 40 books.
```

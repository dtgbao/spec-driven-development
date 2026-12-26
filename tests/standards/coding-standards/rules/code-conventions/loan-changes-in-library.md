---
title: Change a loan only in a method of Library
impact: HIGH
---

- Each loan rule then has one place to read and to change.
- A second writer of a loan can go past a rule that comes later.

**Incorrect (a tool of the desk changes the loan):**

```python
loan = library.loans()[0]
loan.returned = today
```

**Correct (the method has the rules of a return):**

```python
fee = library.return_book(loan.id, today)
```

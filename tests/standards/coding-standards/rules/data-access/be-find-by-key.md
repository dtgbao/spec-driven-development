---
title: Get a loan or a book by its key from the dictionary
impact: MEDIUM
---

- A scan of all loans gives the same result, but it gets slower with each loan.

**Incorrect (reads each loan of the branch):**

```python
loan = next((l for l in self.loans() if l.id == loan_id), None)
```

**Correct (one lookup):**

```python
loan = self._loans.get(loan_id)
```

## Reference

- Mapping types, dict: https://docs.python.org/3.14/library/stdtypes.html#mapping-types-dict

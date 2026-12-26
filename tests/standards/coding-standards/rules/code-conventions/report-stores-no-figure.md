---
title: Calculate each figure of a report from the loans
impact: MEDIUM
---

- A stored figure is a second copy of the loans, and each new method must keep it correct.

**Incorrect (Library keeps a total for one report):**

```python
loan.fee = late_fee(loan.due, today)
self.fees_today += loan.fee
```

**Correct (the report reads the loans):**

```python
def fees_on(library: Library, day: date) -> Decimal:
    return sum((l.fee for l in library.loans() if l.returned == day), Decimal("0.00"))
```

---
title: Test one loan rule in each test
impact: MEDIUM
---

- The name of the failed test then tells which rule is broken.
- A test of two rules stops at the first failure and hides the second.

**Incorrect (the limit and the return in one test):**

```python
def test_loans(self):
    self.assertEqual(self.library.return_book(loan.id, DAY), Decimal("0.00"))
    with self.assertRaises(LoanError):
        self.library.checkout("m1", "isbn-4", DAY)
```

**Correct (the test has the name of one rule):**

```python
def test_loan_limit(self):
    with self.assertRaises(LoanError):
        self.library.checkout("m1", "isbn-4", DAY)
```

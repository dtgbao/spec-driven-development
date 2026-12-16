# Testing standards

Test layout and test data in `tests/`.

| ID | Impact | Rule |
|---|---|---|
| `test-fixed-day` | HIGH | Use one constant date in each test |
| `test-public-entry` | MEDIUM | Test through the package entry |

## `test-fixed-day`: Use one constant date in each test

**Impact:** HIGH. A test with today's date fails on some days, for example at the end of a month.

**Evidence:** `tests/test_loans.py:7`

**Incorrect (the result depends on the day of the run):**

```python
loan = self.library.checkout("m1", "isbn-1", date.today())
```

**Correct (one constant day for the file):**

```python
DAY = date(2026, 3, 1)
loan = self.library.checkout("m1", "isbn-1", DAY)
```

## `test-public-entry`: Test through the package entry

**Impact:** MEDIUM. A test of a private name breaks when the module changes inside.

**Evidence:** `tests/test_loans.py:5`

**Incorrect (an import of a module inside the package):**

```python
from lending.loans import late_fee
```

**Correct (an import from the package):**

```python
from lending import Book, Catalog, Library, LoanError
```

## Open

- Coverage limit: none. CI does not exist yet.

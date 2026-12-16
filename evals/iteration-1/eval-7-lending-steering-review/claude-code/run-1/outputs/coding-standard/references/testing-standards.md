# Testing standards

Tests in `tests/`. The date rule that the tests rely on is `code-caller-passes-date` in `code-conventions.md`. The standard library only: see `dependencies.md`.

| ID | Impact | Rule |
|---|---|---|
| `test-change-with-test` | HIGH | Put a test for each change of behavior in the same commit as the change |
| `test-unittest-setup` | MEDIUM | Write tests as `unittest.TestCase` methods, and build the catalog and library in `setUp` |
| `test-fixed-date` | MEDIUM | Give each test file a `DAY` constant. Derive other dates from literals |
| `test-name-behavior` | LOW | Name a test `test_<behavior>` in plain words |
| `test-run-command` | LOW | Run the suite with the command of `README.md` |

## `test-change-with-test`: Put a test for each change of behavior in the same commit as the change

**Impact:** HIGH. Commit 6ced34b changed `late_fee` with no test. The due-date case went through, and `late_fee` still charges 0.25 for a book returned on time.
**Evidence:** user, 2026-12-16; d0c3936 and 8664579 (change with tests); 6ced34b (change without a test)

**Incorrect (6ced34b: the rule changes, no test file in the commit):**

```
 src/lending/loans.py | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
```

**Correct (d0c3936: the rule and its test land together):**

```
 src/lending/loans.py | 4 ++++
 tests/test_loans.py  | 6 ++++++
 2 files changed, 10 insertions(+)
```

## `test-unittest-setup`: Write tests as `unittest.TestCase` methods, and build the catalog and library in `setUp`

**Impact:** MEDIUM. Each test gets a fresh library, so a loan from one test never counts in the next. A pytest function needs a package that the repository does not have.
**Evidence:** `tests/test_loans.py:10`, `tests/test_report.py:11`

**Incorrect (pytest style, a shared module-level library):**

```python
import pytest

library = Library(catalog)

def test_loan_limit():
    ...
```

**Correct (`TestCase` with `setUp`):**

```python
class LoanTests(unittest.TestCase):
    def setUp(self):
        catalog = Catalog()
        for n in range(1, 6):
            catalog.add(Book(f"isbn-{n}", f"Title {n}", f"Author {n}"))
        self.library = Library(catalog)
```

## `test-fixed-date`: Give each test file a `DAY` constant. Derive other dates from literals

**Impact:** MEDIUM. A test that reads the clock changes with the day, and a fee test then fails on some days only.
**Evidence:** `tests/test_loans.py:7`, `tests/test_report.py:8`, 8ba4542

**Incorrect (the clock):**

```python
loan = self.library.checkout("m1", "isbn-1", date.today())
```

**Correct (a fixed `DAY`, and dates written as `date(...)` literals):**

```python
DAY = date(2026, 3, 1)

loan = self.library.checkout("m1", "isbn-1", DAY)
self.library.return_book(loan.id, date(2026, 3, 18))
```

## `test-name-behavior`: Name a test `test_<behavior>` in plain words

**Impact:** LOW. A name like `test_1` or `test_fee` says nothing when it fails.
**Evidence:** `tests/test_loans.py:17`, `tests/test_loans.py:30`, `tests/test_report.py:18`

**Incorrect (no behavior in the name):**

```python
def test_fee(self): ...
```

**Correct (the behavior and its outcome):**

```python
def test_early_return_is_free(self): ...
def test_fees_on_sums_one_day(self): ...
```

## `test-run-command`: Run the suite with the command of `README.md`

**Impact:** LOW. Without `PYTHONPATH=src`, `from lending import ...` fails, because the package is in `src/`.
**Evidence:** `README.md:7`

**Incorrect (no path, and a runner that the repository does not use):**

```
pytest
python3 -m unittest
```

**Correct (the command of the README):**

```
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Open

- No test covers a return on the due date, an unknown ISBN, a book that is already on loan, or an unknown loan id. The due-date test must be written when `late_fee` is fixed.

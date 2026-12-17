# Public API

What a caller of `lending` sees. The errors that it must catch are in `error-handling.md`.

| ID | Impact | Rule |
|---|---|---|
| `pub-export-through-init` | HIGH | Export each public name from `src/lending/__init__.py`, in the import and in `__all__` |
| `pub-underscore-is-private` | MEDIUM | Treat a name with a leading underscore as private. Read state through a method |

## `pub-export-through-init`: Export each public name from `src/lending/__init__.py`, in the import and in `__all__`

**Impact:** HIGH. A caller that imports from `lending.loans` ties itself to the file layout, and a later move of the class breaks that caller.
**Evidence:** `src/lending/__init__.py:1`, `src/lending/__init__.py:4`, `tests/test_loans.py:5`

**Incorrect (the caller reaches into a module, and the name is not in `__all__`):**

```python
from lending.loans import Library, LoanError
```

**Correct (the package exports the name):**

```python
from .catalog import Book, Catalog
from .loans import Library, Loan, LoanError

__all__ = ["Book", "Catalog", "Library", "Loan", "LoanError"]
```

## `pub-underscore-is-private`: Treat a name with a leading underscore as private. Read state through a method

**Impact:** MEDIUM. `_loans` is a dict that `Library` may change. `loans()` returns a copy as a list, so a caller that reads through it does not depend on the storage.
**Evidence:** `src/lending/loans.py:38`, `src/lending/loans.py:41`, `src/lending/report.py:10`

**Incorrect (the report reads the storage):**

```python
sum((l.fee for l in library._loans.values() if l.returned == day), Decimal("0.00"))
```

**Correct (the report calls the method):**

```python
sum((l.fee for l in library.loans() if l.returned == day), Decimal("0.00"))
```

## Open

- `fees_on` and `on_loan` of `src/lending/report.py` are not in `__all__`, and the tests import them with `from lending.report import fees_on, on_loan`. Whether `report` is a public module or its functions belong in `__init__.py` is not decided.
- No version number, `CHANGELOG.md` or release tag exists. The deprecation rule is not decided.

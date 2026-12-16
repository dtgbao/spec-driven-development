# Error handling

How a failure leaves `src/lending/`. The messages of this file apply to `LoanError` only.

| ID | Impact | Rule |
|---|---|---|
| `err-loan-error-for-rule-breaks` | HIGH | Raise `LoanError` when a lending rule fails. Do not return a flag, and do not raise a built-in error |
| `err-message-reason-and-value` | MEDIUM | Write the message as `reason: value`, in lower case, with no full stop |
| `err-none-for-lookup-miss` | MEDIUM | Let a plain lookup return `None`. The caller that needs a hit raises `LoanError` |

## `err-loan-error-for-rule-breaks`: Raise `LoanError` when a lending rule fails. Do not return a flag, and do not raise a built-in error

**Impact:** HIGH. A caller catches one type for every rule of the desk. A `False` return or a `ValueError` slips past that `except`, or is ignored.
**Evidence:** `src/lending/loans.py:13`, `src/lending/loans.py:46`, `src/lending/loans.py:51`, `src/lending/loans.py:61`, `tests/test_loans.py:23`

**Incorrect (a flag, and a built-in error):**

```python
if len(active) >= MAX_LOANS:
    return None
if loan.returned is not None:
    raise ValueError("already returned")
```

**Correct (one domain error):**

```python
if len(active) >= MAX_LOANS:
    raise LoanError(f"loan limit reached: {member_id}")
```

## `err-message-reason-and-value`: Write the message as `reason: value`, in lower case, with no full stop

**Impact:** MEDIUM. The same shape in each message lets a caller or a log search match on the reason, and shows which member, book or loan failed.
**Evidence:** `src/lending/loans.py:46`, `src/lending/loans.py:48`, `src/lending/loans.py:51`, `src/lending/loans.py:59`, `src/lending/loans.py:61`

**Incorrect (no value, a capital, a full stop):**

```python
raise LoanError("The member has too many loans.")
```

**Correct (reason, then the value):**

```python
raise LoanError(f"book is on loan: {isbn}")
raise LoanError(f"unknown loan: {loan_id}")
```

## `err-none-for-lookup-miss`: Let a plain lookup return `None`. The caller that needs a hit raises `LoanError`

**Impact:** MEDIUM. `Catalog.find` has other callers that accept a miss. If it raises, each of them needs a `try`. If `Library` does not check for `None`, a miss shows as an `AttributeError`.
**Evidence:** `src/lending/catalog.py:20`, `src/lending/loans.py:45`, `src/lending/loans.py:57`

**Incorrect (the lookup raises, and the caller trusts it):**

```python
def find(self, isbn: str) -> Book:
    return self._books[isbn]  # KeyError
```

**Correct (the lookup returns `None`, the rule raises):**

```python
def find(self, isbn: str) -> Book | None:
    return self._books.get(isbn)

if self.catalog.find(isbn) is None:
    raise LoanError(f"unknown isbn: {isbn}")
```

## Open

- No logging exists. What to log at each level is not decided.

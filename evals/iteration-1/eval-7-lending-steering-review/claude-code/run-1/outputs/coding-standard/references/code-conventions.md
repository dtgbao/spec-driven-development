# Code conventions

Money, dates, fees, constants and type hints in `src/lending/`. Errors are in `error-handling.md`. Exports are in `public-api.md`.

| ID | Impact | Rule |
|---|---|---|
| `code-decimal-money` | HIGH | Hold every amount of money as `Decimal`, built from a string and quantized to 0.01 |
| `code-caller-passes-date` | HIGH | Take the date as a parameter. Never read the clock in `src/lending/` |
| `code-late-means-after-due` | HIGH | A book is late only when `returned > due`. A book returned on its due date owes no fee |
| `code-limits-are-constants` | MEDIUM | Put each business limit in a named module constant |
| `code-modern-type-hints` | LOW | Annotate every signature with built-in generics and union types |

## `code-decimal-money`: Hold every amount of money as `Decimal`, built from a string and quantized to 0.01

**Impact:** HIGH. A `float` fee drifts by fractions of a cent. The desk compares `fees_on` with the cash drawer each evening (8664579), so a drift shows as a missing coin.
**Evidence:** `src/lending/loans.py:10`, `src/lending/loans.py:32`

**Incorrect (float rounds in binary, and the sum no longer matches the drawer):**

```python
DAILY_FEE = 0.25
fee = DAILY_FEE * days_late
total = sum(l.fee for l in loans)
```

**Correct (string constructor, explicit quantize, `Decimal` start value for the sum):**

```python
DAILY_FEE = Decimal("0.25")
return (DAILY_FEE * days_late).quantize(Decimal("0.01"))
# src/lending/report.py:10
return sum((l.fee for l in library.loans() if l.returned == day), Decimal("0.00"))
```

## `code-caller-passes-date`: Take the date as a parameter. Never read the clock in `src/lending/`

**Impact:** HIGH. A call to `date.today()` makes the result depend on the day of the run. Tests then need a clock patch, or they fail at midnight.
**Evidence:** 8ba4542 ("Callers pass the date, so that tests need no clock"), `src/lending/loans.py:44`, `src/lending/loans.py:56`

**Incorrect (hidden clock):**

```python
def checkout(self, member_id: str, isbn: str) -> Loan:
    today = date.today()
```

**Correct (the date is an argument):**

```python
def checkout(self, member_id: str, isbn: str, today: date) -> Loan:
    ...
    loan = Loan(next(self._ids), member_id, isbn, today, today + timedelta(days=LOAN_DAYS))
```

## `code-late-means-after-due`: A book is late only when `returned > due`. A book returned on its due date owes no fee

**Impact:** HIGH. The desk wanted a late book to cost at least one day, because a fee of 0.00 for a late book confused the staff (6ced34b). A book on its due date is not late, so it must cost 0.00.
**Evidence:** user, 2026-12-16; 6ced34b

The code does not follow this rule today: `late_fee` tests `days_late < 0`, so a return on the due date costs 0.25. Apply the rule for new code, and do not copy the current test. Do not change `late_fee` unless the user asks. See `## Open` in `SKILL.md`.

**Incorrect (this is the current code: day 0 is treated as late):**

```python
days_late = (returned - due).days
if days_late < 0:
    return Decimal("0.00")
return (DAILY_FEE * max(days_late, 1)).quantize(Decimal("0.01"))
```

**Correct (the intended form. It is not yet in the repository):**

```python
days_late = (returned - due).days
if days_late <= 0:
    return Decimal("0.00")
return (DAILY_FEE * days_late).quantize(Decimal("0.01"))
```

## `code-limits-are-constants`: Put each business limit in a named module constant

**Impact:** MEDIUM. A literal `3` or `14` inside a condition hides the rule. The tests and the desk then have no one place to find it.
**Evidence:** `src/lending/loans.py:8`, d0c3936

**Incorrect (a literal in the check):**

```python
if len(active) >= 3:
    raise LoanError(f"loan limit reached: {member_id}")
```

**Correct (a named constant at the top of the module):**

```python
MAX_LOANS = 3
...
if len(active) >= MAX_LOANS:
    raise LoanError(f"loan limit reached: {member_id}")
```

## `code-modern-type-hints`: Annotate every signature with built-in generics and union types

**Impact:** LOW. A mix of `typing.Optional` and `list[...]` in one package reads as two styles. The repository uses one.
**Evidence:** `src/lending/catalog.py:15`, `src/lending/catalog.py:20`, `src/lending/loans.py:24`

**Incorrect (`typing` aliases):**

```python
from typing import Dict, List, Optional

def find(self, isbn: str) -> Optional[Book]: ...
def all(self) -> List[Book]: ...
```

**Correct (built-in generics, `| None`, and `-> None` on `__init__`):**

```python
def __init__(self) -> None:
    self._books: dict[str, Book] = {}

def find(self, isbn: str) -> Book | None:
    return self._books.get(isbn)
```

## Open

- Fee on the due date, and the `max(days_late, 1)` that has no effect after the fix: see `## Open` in `SKILL.md`.

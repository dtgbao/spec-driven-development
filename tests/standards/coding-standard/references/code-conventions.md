# Code conventions

Names, money and dates in `src/lending/`.

| ID | Impact | Rule |
|---|---|---|
| `code-decimal-money` | CRITICAL | Keep each amount of money in a Decimal |
| `code-date-argument` | HIGH | Get the date from the caller |
| `code-loan-error` | MEDIUM | Raise LoanError for each broken loan rule |

## `code-decimal-money`: Keep each amount of money in a Decimal

**Impact:** CRITICAL. A float adds a rounding error to each fee. The fee report then differs from the receipt.

**Evidence:** `src/lending/loans.py:10`, `src/lending/loans.py:28`, https://docs.python.org/3.11/library/decimal.html#decimal.Decimal.quantize

**Incorrect (a float, so 0.1 + 0.2 is not 0.3):**

```python
DAILY_FEE = 0.25
fee = DAILY_FEE * days_late
```

**Correct (a Decimal, rounded to cents):**

```python
DAILY_FEE = Decimal("0.25")
fee = (DAILY_FEE * days_late).quantize(Decimal("0.01"))
```

## `code-date-argument`: Get the date from the caller

**Impact:** HIGH. A call to the clock makes a test depend on the day of the run.

**Evidence:** `src/lending/loans.py:44`, `README.md:3`

**Incorrect (the function reads the clock):**

```python
def checkout(self, member_id: str, isbn: str) -> Loan:
    today = date.today()
```

**Correct (the caller gives the date):**

```python
def checkout(self, member_id: str, isbn: str, today: date) -> Loan:
```

## `code-loan-error`: Raise LoanError for each broken loan rule

**Impact:** MEDIUM. The staff tools catch only LoanError and show its message.

**Evidence:** `src/lending/loans.py:13`, `src/lending/loans.py:51`

**Incorrect (a general error, so the staff tool stops):**

```python
raise ValueError("too many loans")
```

**Correct (LoanError, with the rule and the ID):**

```python
raise LoanError(f"loan limit reached: {member_id}")
```

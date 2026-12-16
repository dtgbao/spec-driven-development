# Design Document: loan-renewal

## Overview

`Library.renew(loan_id)` in `src/lending/loans.py` moves the due date of an active loan by 14 days, once. A new `renewals` count on `Loan` holds the state. `return_book` and `late_fee` stay as they are: they read `loan.due`, so the fee follows the new date.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Extension basis | `loan.due + timedelta(days=RENEWAL_DAYS)` | From the old due date, not from today, so no day is lost |
| Signature | `renew(loan_id)`, no `today` | Nothing reads the date, so an overdue loan renews like any other (`code-caller-passes-date` applies only when a date is needed) |
| Limits | `RENEWAL_DAYS = 14`, `MAX_RENEWALS = 1` | Named constants (`code-limits-are-constants`) |

---

## Architecture

The change is in `Library` and `Loan`. The checks run in the order of `return_book`: unknown, returned, then the limit.

```mermaid
flowchart TD
    A[renew loan_id] --> B{loan exists?}
    B -- no --> E1[LoanError unknown loan]
    B -- yes --> C{returned?}
    C -- yes --> E2[LoanError loan already returned]
    C -- no --> D{renewals >= MAX_RENEWALS?}
    D -- yes --> E3[LoanError renewal limit reached]
    D -- no --> F[due += RENEWAL_DAYS, renewals += 1, return loan]
```

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Loans | `src/lending/loans.py:8` | Two constants |
| Loan | `src/lending/loans.py:17` | New field `renewals` |
| Library | `src/lending/loans.py:35` | New method `renew` |
| Return | `src/lending/loans.py:63` | None. It reads `loan.due` |
| Report | `src/lending/report.py:8` | None. It reads `fee`, not `due` |
| Exports | `src/lending/__init__.py:2` | None. `Library`, `Loan` and `LoanError` are exported |
| Tests | `tests/test_loans.py` | New cases |

### Alternatives Considered

#### Shape A: Count on the loan (selected)

```python
@dataclass
class Loan:
    renewals: int = 0

class Library:
    def renew(self, loan_id: int) -> Loan: ...
```

#### Shape B: Count in the library

```python
class Library:
    _renewals: dict[int, int]
    def renew(self, loan_id: int) -> Loan: ...
```

**Reason:** The count would live apart from the loan. The `Loan` objects that `loans()` returns would not show it, and each state of a loan would have two owners.

---

## Components and Interfaces

### `Library.renew(loan_id: int) -> Loan`

It goes after `return_book`. It finds the loan, checks the three rules, and moves the due date.

```python
loan.due += timedelta(days=RENEWAL_DAYS)
loan.renewals += 1
return loan
```

**Raises:** `LoanError` for an unknown loan, a returned loan, or a loan that has `MAX_RENEWALS` renewals.

---

## Data Models

`Loan` gets one field with a default, so each existing `Loan(...)` call stays valid.

```python
@dataclass
class Loan:
    ...
    fee: Decimal = Decimal("0.00")
    renewals: int = 0  # new
```

---

## Error Handling

| Condition | Guard | Error message |
|-----------|-------|---------------|
| Unknown loan | `loan is None` | `"unknown loan: {loan_id}"` |
| Loan already returned | `loan.returned is not None` | `"loan already returned: {loan_id}"` |
| Renewed once | `loan.renewals >= MAX_RENEWALS` | `"renewal limit reached: {loan_id}"` |

---

## Testing Strategy

The cases extend `tests/test_loans.py` (`LoanTests`, `unittest`). All cases use `DAY = 2026-03-01`, so a new loan is due on 2026-03-15, and the library of `setUp`.

### Seams

- **S1** (small): `Library.checkout`, `Library.renew` and `Library.return_book`. Catches: a wrong due date, a missing guard, a wrong fee. Misses: nothing about wiring. The package has no other layer.

### Unit Tests

Test one operation at a time through `Library` (S1):

- **TC-1**: Member `m1` checks out `isbn-1` on `DAY`, then the loan is renewed → due date is 2026-03-29 (1.1)
- **TC-2**: Member `m1` checks out `isbn-1` on `DAY`, then the loan is renewed → the returned loan has the id of that loan and due date 2026-03-29 (1.2)

### Integration Tests

Test a flow of many steps through `Library` (S1):

- **TC-6**: Check out on `DAY`, renew, return on 2026-03-31 → fee is 0.50 (5.1)
- **TC-7**: Check out on `DAY`, return on 2026-03-18, no renewal → fee is 0.75 (5.2)

### Edge Cases

Test the refusals through `Library` (S1):

- **TC-3**: Check out on `DAY`, renew twice → the second call raises `LoanError` with `renewal limit reached: 1` (2.1)
- **TC-4**: Check out on `DAY`, return on `DAY`, renew → `LoanError` with `loan already returned: 1` (3.1)
- **TC-5**: Renew loan id 99 on an empty library → `LoanError` with `unknown loan: 99` (4.1)

### Blast Radius

**Safety fact:** A loan that is never renewed has the same due date and the same fee as before the change.

**Proof:** TC-7

| Code | What can break |
|------|----------------|
| `src/lending/loans.py:63` | `return_book` reads `loan.due`, so a wrong update of `due` changes a fee |
| `src/lending/report.py:10` | `fees_on` sums `fee`, so a wrong fee shows in the cash drawer total |

---

## Correctness Properties

### Property 1: A loan renews once

For any active loan and any number of calls n ≥ 1 to `renew`, the due date is the original due date plus 14 days.

**Validates: Requirements 1.1, 2.1**

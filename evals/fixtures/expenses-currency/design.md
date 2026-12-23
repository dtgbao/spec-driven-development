# Bugfix Design: rate-lookup-fix

## Overview

`load_settings` gives the default base currency only when the name is absent. The fix gives it for an empty value too.

---

## Bug Details

The deploy tool sets the name with no value, so the default does not apply.

```python
base_currency=env.get("BASE_CURRENCY", "EUR"),  # "" when the line is BASE_CURRENCY=
```

---

## Root Cause

The default of `env.get` covers an absent name, not an empty value. The line came with commit dc068c7, and no test had an empty value. `Rates` only shows the symptom: it puts the empty value into the address.

| Part | Place |
|---|---|
| Cause | `src/expenses/config.py:27` |
| Symptom | `src/expenses/rates.py:23` |

---

## Fix Implementation

Use `EUR` if the value is empty without its spaces. Else keep the value as it is.

```python
currency = env.get("BASE_CURRENCY", "")
...
base_currency=currency if currency.strip() else "EUR",
```

### Systems Touched

| System | File | Change |
|---|---|---|
| Settings | `src/expenses/config.py:27` | `load_settings` reads the value |
| Rates | `src/expenses/rates.py:23` | None. It reads the corrected value |

### Alternatives Considered

#### Shape A: correct the value in `load_settings` (selected)

```python
def load_settings(env: Mapping[str, str]) -> Settings: ...
```

#### Shape B: use the default in `Rates`

```python
def _fetch(self, currency: str) -> Decimal: ...
```

**Reason:** Shape B leaves a wrong value in `Settings`, and two modules then own the default.

---

## Blast Radius

### Risks

- `src/expenses/rates.py:23` puts the base currency into each address, so a wrong value breaks each lookup.

**Safety fact:** a `BASE_CURRENCY` with a value gives the same address as before.

**Proof:** TC-5

---

## Testing Strategy

The cases use `RATES_URL` `https://rates.example.invalid` and `RATES_TOKEN` `token-1`. A fake transport records each address.

- **S1** (small): `load_settings`, and `Rates.rate` with these settings. Catches: a wrong base currency or address. Misses: the real rate service.

### Exploration Tests

Test the settings and the address (S1):

- **TC-1**: Load an empty `BASE_CURRENCY` → the base currency is `EUR` (1.1, 2.1)
- **TC-2**: Look up USD with an empty `BASE_CURRENCY` → one request, to `https://rates.example.invalid/USD/EUR` (1.1, 2.1)
- **TC-3**: Load a `BASE_CURRENCY` of two spaces → the base currency is `EUR` (1.2, 2.2)

### Preservation Tests

Test the settings and the address (S1):

- **TC-4**: Load with no `BASE_CURRENCY` → the base currency is `EUR` (3.1)
- **TC-5**: Look up USD with `BASE_CURRENCY` `GBP` → one request, to `https://rates.example.invalid/USD/GBP` (3.2)
- **TC-6**: Load an empty `RATES_TOKEN` → raises `ConfigError` with `missing setting: RATES_TOKEN` (3.3)
- **TC-7**: Look up `ZZZ`, and the service answers 404 → raises `RateError` with `no rate for ZZZ` after one request (3.4)
- **TC-8**: Load a `BASE_CURRENCY` of `GBP` with a space before and after it → the base currency is the same text, with its two spaces (3.5)

---

## Correctness Properties

**No property:** the rule has a small number of exact cases, and the test cases cover each one.

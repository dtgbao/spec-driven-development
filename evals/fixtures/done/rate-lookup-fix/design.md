# Design Document: rate-lookup-fix

## Overview

`load_settings` gives `"EUR"` when BASE_CURRENCY is empty after `str.strip()`. A non-empty value stays as it is, without strip. No other module changes.

---

## Bug Details

The new deploy tool writes `BASE_CURRENCY=` with no value. `load_settings` uses the default only for an absent key, so the empty value goes into the URL.

```python
# src/expenses/config.py:27
base_currency=env.get("BASE_CURRENCY", "EUR"),   # BASE_CURRENCY="" -> "" ; "\t" -> "\t"

# src/expenses/rates.py:23
f"{s.rates_url}/{currency}/{s.base_currency}"     # -> https://rates.example.invalid/USD/  -> 404
```

---

## Root Cause

The default of `env.get` applies only when the key is absent. Commit dc068c7 added this line with `required()` for the two mandatory settings, but gave BASE_CURRENCY no blank check.

| Line | Value today | Source |
|------|-------------|--------|
| `src/expenses/config.py:27` | `""` for `BASE_CURRENCY=` | `git log -S` gives dc068c7 |
| `src/expenses/rates.py:23` | URL ends in `/USD/` | Only reader of `base_currency` |

---

## Fix Implementation

Read the raw value, and use `"EUR"` when it is blank.

```python
def load_settings(env: Mapping[str, str]) -> Settings:
    """Read all settings at the start of the app, so that a wrong value stops the start and not a request."""
    base_currency = env.get("BASE_CURRENCY", "")
    return Settings(
        rates_url=required(env, "RATES_URL"),
        rates_token=required(env, "RATES_TOKEN"),
        base_currency=base_currency if base_currency.strip() else "EUR",
    )
```

The check strips, but the result does not, so `" GBP "` stays `" GBP "` (3.2).

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Settings loading | `src/expenses/config.py:27` | Blank BASE_CURRENCY gives `"EUR"` |
| Rate lookup | `src/expenses/rates.py:23` | None. It reads `base_currency` |
| Settings type | `src/expenses/config.py:12` | None. Default stays `"EUR"` |
| Config tests | `tests/test_config.py` | New cases |
| Rate tests | `tests/test_rates.py` | New cases |

### Alternatives Considered

#### Shape A: blank check in `load_settings` (selected)

```python
def load_settings(env: Mapping[str, str]) -> Settings  # base_currency is never blank
```

#### Shape B: fallback in `Rates._fetch`

```python
def _fetch(self, currency: str) -> Decimal  # uses "EUR" when settings.base_currency is blank
```

**Reason:** Shape B puts a settings default in the rate module and keeps a blank value in `Settings`. The intent keeps settings in one module.

---

## Testing Strategy

Extend `tests/test_config.py` and `tests/test_rates.py`. All cases share this setup:

- `ENV`: RATES_URL `https://rates.example.invalid`, RATES_TOKEN `token-1`, no BASE_CURRENCY
- `ok`: a mock transport that returns status 200 and rate `"0.92"`
- `lookup`: load settings from the env, build `Rates` with that settings and the transport, get the rate of `"USD"`
- `url`: the first argument of the first transport call

### Seams

- **S1** (small): `load_settings(env) -> Settings`. Catches: wrong `base_currency` value. Misses: URL building.
- **S2** (small): `load_settings` then `Rates.rate(currency)` with a mock transport. Catches: wrong URL path. Misses: the real rate service.

### Exploration Tests

These fail before the fix. Unit tests through `load_settings` (S1):

- **TC-1**: `ENV` plus BASE_CURRENCY `""` → `base_currency` is `"EUR"` (1.1, 2.1)
- **TC-2**: `ENV` plus BASE_CURRENCY `"   "` → `base_currency` is `"EUR"` (1.2, 2.2)
- **TC-3**: `ENV` plus BASE_CURRENCY `"\t"` → `base_currency` is `"EUR"` (1.2, 2.2)

Integration tests through `lookup` with `ok` (S2):

- **TC-4**: `ENV` plus BASE_CURRENCY `""` → `url` is `https://rates.example.invalid/USD/EUR` (1.1, 2.1)
- **TC-5**: `ENV` plus BASE_CURRENCY `"   "` → `url` is `https://rates.example.invalid/USD/EUR` (1.2, 2.2)

### Preservation Tests

These pass before and after the fix. Through `load_settings` (S1):

- **TC-6**: `ENV` with no BASE_CURRENCY → `base_currency` is `"EUR"` (3.1)
- **TC-7**: `ENV` plus BASE_CURRENCY `"GBP"` → `base_currency` is `"GBP"` (3.2)
- **TC-8**: `ENV` plus BASE_CURRENCY `" GBP "` → `base_currency` is `" GBP "` (3.2)
- **TC-9**: `ENV` with RATES_URL `""` → ConfigError with message `missing setting: RATES_URL` (3.3)
- **TC-10**: `ENV` with RATES_TOKEN `" "` → ConfigError with message `missing setting: RATES_TOKEN`; existing `test_missing_setting` (3.3)

Through `lookup` (S2):

- **TC-11**: `ENV` with no BASE_CURRENCY, transport `ok` → `url` is `https://rates.example.invalid/USD/EUR` (3.1)
- **TC-12**: Transport answers 404 for `"XXX"` → RateError with message `no rate for XXX`, 1 transport call; existing `test_refused_request_runs_once` (3.4)
- **TC-13**: Call fails 3 times as retryable → last error, 3 calls, sleeps 0.2 and 0.4; existing `test_gives_the_last_error_after_three_attempts` (3.5)
- **TC-14**: Run the test command → the existing 16 tests pass (3.6)

### Blast Radius

**Safety fact:** A BASE_CURRENCY value with any non-whitespace character reaches `Settings` byte for byte.

**Proof:** TC-8

| Code | What can break |
|------|----------------|
| `src/expenses/rates.py:23` | The URL changes for each value that the fix changes, so only blank values must change |
| `src/expenses/config.py:25-26` | A wrong edit can change the `required()` checks of RATES_URL and RATES_TOKEN |

---

## Correctness Properties

### Property 1: Blank gives EUR, other values pass unchanged

For any BASE_CURRENCY string `v`, `base_currency` is `"EUR"` when `v.strip()` is empty, and `v` in all other cases.

**Validates: Requirements 2.1, 2.2, 3.2**

# Bugfix Requirements Document

## Introduction

The new customer's deploy tool writes `BASE_CURRENCY=` with no value, so each rate lookup fails with "no rate for USD". An empty or blank BASE_CURRENCY must give "EUR", the same as an absent one.

**Limits**

- Settings stay read only in `src/expenses/config.py`.
- No change to the "no rate" message, the retry rules, the README or non-empty values.
- Blank means empty after `str.strip()`, as in `required()`. Tabs count.

### Reproduction Steps

1. Use env `{"RATES_URL": "https://rates.example.invalid", "RATES_TOKEN": "token-1", "BASE_CURRENCY": ""}`.
2. Call `load_settings(env)`, then `Rates(settings, transport).rate("USD")` with a transport that gives 404.
3. `base_currency` is `""`, the URL is `https://rates.example.invalid/USD/`, and the result is `RateError("no rate for USD")`.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN BASE_CURRENCY is `""`, THEN the system sets `base_currency` to `""` and requests `{RATES_URL}/USD/` (`config.py:27`, `rates.py:23`)

1.2 WHEN BASE_CURRENCY is only whitespace, such as `"   "` or `"\t"`, THEN the system sets `base_currency` to that value and requests `{RATES_URL}/USD/` plus that value

### Expected Behavior (Correct)

2.1 WHEN BASE_CURRENCY is `""`, THEN the system SHALL set `base_currency` to `"EUR"` and request `{RATES_URL}/USD/EUR`

2.2 WHEN BASE_CURRENCY is only whitespace, such as `"   "` or `"\t"`, THEN the system SHALL set `base_currency` to `"EUR"` and request `{RATES_URL}/USD/EUR`

### Unchanged Behavior (Regression Prevention)

3.1 WHEN BASE_CURRENCY is absent, THEN the system SHALL CONTINUE TO set `base_currency` to `"EUR"` and request `{RATES_URL}/USD/EUR`

3.2 WHEN BASE_CURRENCY is a non-empty value, such as `"GBP"` or `" GBP "`, THEN the system SHALL CONTINUE TO use that value unchanged

3.3 WHEN RATES_URL or RATES_TOKEN is absent or blank, THEN the system SHALL CONTINUE TO raise `ConfigError("missing setting: <name>")`

3.4 WHEN the rate service answers 404, THEN the system SHALL CONTINUE TO call it once and raise `RateError("no rate for <currency>")`

3.5 WHEN the rate service answers 429, 5xx or times out, THEN the system SHALL CONTINUE TO retry up to 3 attempts with delays 0.2s and 0.4s

3.6 WHEN `PYTHONPATH=src python3 -m unittest discover -s tests` runs, THEN the system SHALL CONTINUE TO pass the existing 16 tests

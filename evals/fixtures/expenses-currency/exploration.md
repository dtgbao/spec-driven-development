# Exploration: rate-lookup-fix

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 16 tests)
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- `Rates.rate(currency)` asks `<rates_url>/<currency>/<base_currency>`. `src/expenses/rates.py:23`
- A status that is not 200, 429 or 5xx raises `RateError("no rate for <currency>")` with no retry. `src/expenses/rates.py:28`
- `load_settings` reads the base currency with `env.get("BASE_CURRENCY", "EUR")`. The default applies only when the name is absent. `src/expenses/config.py:27`
- With `BASE_CURRENCY=""`, `base_currency` is `""`, and the lookup of USD asks `/USD/`, which has no base currency.
- `required()` strips the value, and an empty value raises `ConfigError`. `src/expenses/config.py:15`
- No test sets `BASE_CURRENCY`. `tests/test_config.py:10` checks the default when it is absent.

## Why it is so
- All settings are read in `config.py` at start, because two modules read one value under different names and a deploy used the wrong rate service. dc068c7
- Retry only on `retryable=True`, because an old script repeated a refused request 40 times and the rate service blocked us. 592e3ad
- Why an empty `BASE_CURRENCY` has no check: unknown.

## What the change can touch
- `load_settings`, the only place that reads the base currency. `src/expenses/config.py:22`
- `Rates._fetch`, the only reader of `base_currency`. `src/expenses/rates.py:23`

## Not answered by the code
- The value of `BASE_CURRENCY` on the server that fails.
- The correct result for an empty value: EUR, or a stop with `ConfigError`.

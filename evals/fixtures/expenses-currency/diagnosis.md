# Diagnosis: rate-lookup-fix

**Symptom:** with an empty `BASE_CURRENCY`, the lookup of USD asks for `/USD/` and stops with `RateError: no rate for USD`.
**Red command:** `PYTHONPATH=src python3 -m unittest tests.test_empty_base_currency`
**Red output:** `'' != 'EUR'`
**Test:** `tests/test_empty_base_currency.py`
**Cause:** the default `EUR` applies only when `BASE_CURRENCY` is absent, not when it is empty. `src/expenses/config.py:27`
**Proof:** with `env.get("BASE_CURRENCY", "") or "EUR"` in that line, the red command passed.

## Steps

1. Call `load_settings` with `RATES_URL`, `RATES_TOKEN` and an empty `BASE_CURRENCY`.
2. The base currency is `""`, not `EUR`, so the lookup of USD asks for `/USD/`.

## Hypotheses

| # | Cause | Prediction | Probe | Result |
|---|---|---|---|---|
| 1 | The default does not apply to an empty value | A default for an empty value gives `EUR` | Change `config.py:27` | confirmed |
| 2 | `Rates` drops the base currency | The setting is `EUR`, and the address is `/USD/` | Print the setting | false |
| 3 | The rate service has no USD | `/USD/EUR` gives 404 too | none | not tested |

# Bugfix Requirements Document

## Introduction

Each rate lookup fails with `RateError: no rate for USD` on a server where `BASE_CURRENCY` is empty. The staff of the new customer cannot add expenses in another currency. An empty value must mean EUR, the same as no value.

### Reproduction Steps

1. Call `load_settings` with `RATES_URL` `https://rates.example.invalid`, `RATES_TOKEN` `token-1` and an empty `BASE_CURRENCY`.
2. Look up the rate of USD with these settings.
3. The app asks for `https://rates.example.invalid/USD/`. The service answers 404, and the lookup raises `RateError: no rate for USD`.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN `BASE_CURRENCY` is empty, THEN the system uses an empty base currency and asks for `/USD/`

1.2 WHEN `BASE_CURRENCY` has only spaces, THEN the system uses the spaces as the base currency

### Expected Behavior (Correct)

2.1 WHEN `BASE_CURRENCY` is empty, THEN the system SHALL use `EUR` and ask for `/USD/EUR`

2.2 WHEN `BASE_CURRENCY` has only spaces, THEN the system SHALL use `EUR`

### Unchanged Behavior (Regression Prevention)

3.1 WHEN the environment has no `BASE_CURRENCY`, THEN the system SHALL CONTINUE TO use `EUR`

3.2 WHEN `BASE_CURRENCY` is `GBP`, THEN the system SHALL CONTINUE TO ask for `/USD/GBP`

3.3 WHEN `RATES_TOKEN` is empty, THEN the system SHALL CONTINUE TO stop the start with `ConfigError: missing setting: RATES_TOKEN`

3.4 WHEN the rate service has no rate for `ZZZ`, THEN the system SHALL CONTINUE TO raise `RateError: no rate for ZZZ` after one request

3.5 WHEN `BASE_CURRENCY` is `GBP` with a space before and after it, THEN the system SHALL CONTINUE TO use the value with its spaces

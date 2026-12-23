# Implementation Plan: rate-lookup-fix

## Overview

The guard runs first, so that the present behavior has tests before the code changes. The fix follows.

## Tasks

### 1. Keep the other settings and lookups

_Bugfix: 3.1, 3.2, 3.3, 3.4, 3.5_

- [ ] 1.1 Write tests that pass before the change (TC-4, TC-5, TC-6, TC-7, TC-8)

**Acceptance:** the five tests pass on the present code.

### 2. Use EUR for an empty base currency

_Bugfix: 1.1, 1.2, 2.1, 2.2_

- [ ] 2.1 Write failing tests (TC-1, TC-2, TC-3)
- [ ] 2.2 Use `EUR` in `load_settings` if the value is empty without its spaces

**Acceptance:** an empty `BASE_CURRENCY` gives `EUR`, and the lookup of USD asks for `/USD/EUR`.

### 3. Verify the full suite

- [ ] 3.1 Run all tests
- [ ] 3.2 Check that a set base currency gives the same address (TC-5)

**Acceptance:** all tests pass.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2"] },
    { "id": 2, "tasks": ["3"] }
  ],
  "details": {
    "1": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_base_currency_guard.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_base_currency_guard"
    },
    "2": {
      "design": ["Root Cause", "Fix Implementation"],
      "files": ["src/expenses/config.py", "tests/test_base_currency.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_base_currency"
    },
    "3": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

# Implementation Plan: rate-lookup-fix

## Overview

Task 1 fixes the blank BASE_CURRENCY, and two guards in the same wave lock the unchanged behavior. The final task runs the full suite.

## Tasks

### 1. Use EUR for a blank base currency

_Bugfix: 1.1, 1.2, 2.1, 2.2_

- [x] 1.1 Write failing tests for blank values (TC-1, TC-2, TC-3, TC-4, TC-5)
- [x] 1.2 Read BASE_CURRENCY in `load_settings` with default `""`
- [x] 1.3 Give `"EUR"` when the value is empty after `str.strip()`
- [x] 1.4 Pass a non-blank value without strip
- [ ] 1.5* Write property tests (P1)

**Acceptance:** an empty or blank BASE_CURRENCY gives `"EUR"` and the URL `/USD/EUR`.

### 2. Keep non-blank base currencies unchanged

_Bugfix: 3.1, 3.2_

- [x] 2.1 Write tests that pass before the change (TC-6, TC-7, TC-8, TC-11)

**Acceptance:** an absent BASE_CURRENCY gives `"EUR"`, and a non-blank value reaches `Settings` byte for byte.

### 3. Keep required settings and retry rules

_Bugfix: 3.3, 3.4, 3.5_

- [x] 3.1 Write tests that pass before the change (TC-9, TC-10, TC-12, TC-13)

**Acceptance:** missing settings, 404 answers and retryable errors act as before.

### 4. Verify the full suite

_Bugfix: 3.6_

- [x] 4.1 Run all tests (TC-14)
- [x] 4.2 Check that non-blank values stay unchanged (TC-8)

**Acceptance:** all tests pass, the existing 16 included.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "2", "3"] },
    { "id": 1, "tasks": ["4"] }
  ],
  "details": {
    "1": {
      "design": ["Fix Implementation"],
      "files": ["src/expenses/config.py", "tests/test_config.py", "tests/test_rates.py"],
      "tests": ["tests/test_config.py", "tests/test_rates.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_config tests.test_rates"
    },
    "2": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_base_currency_guard.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_base_currency_guard"
    },
    "3": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_settings_guard.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_settings_guard"
    },
    "4": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

## Notes

- Do not change `src/expenses/rates.py`; it reads `base_currency` only.
- Guard tests live in their own files, so that wave 0 tasks share no file.
- Task 3 copies TC-10, TC-12 and TC-13 from the existing tests; do not edit or remove the originals.

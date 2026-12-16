# Dependencies

What `src/lending/` and `tests/` may import. The test runner follows from this: see `testing-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `dep-stdlib-only` | HIGH | Import only from the Python standard library, in the package and in the tests |

## `dep-stdlib-only`: Import only from the Python standard library, in the package and in the tests

**Impact:** HIGH. The repository has no manifest and no lock file. A third-party import has nowhere to be declared, so a clean checkout fails on the first run.
**Evidence:** `README.md:3`

No source gives the reason for this rule. See `## Open`.

**Incorrect (a package that nothing installs):**

```python
import pytest
from dateutil.relativedelta import relativedelta
```

**Correct (the standard library, as in the code today):**

```python
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from itertools import count
```

## Open

- The reason for "standard library only" is not recorded. Ask the user before you add a manifest or a package.
- The lowest Python version is not declared. The code uses `X | None`, so it needs 3.10 or later.

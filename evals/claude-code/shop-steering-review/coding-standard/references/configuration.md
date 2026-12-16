# Configuration

Environment variables of the backend and the frontend. Test database setup is in `testing-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `config-env-before-import` | HIGH | Set `DATABASE_URL` before you import `app.db`. The engine is made at import time. |
| `config-backend-url` | MEDIUM | Read the backend address from `BACKEND_URL`, with the default `http://localhost:8000`. Do not use a `NEXT_PUBLIC_` variable. |

## `config-env-before-import`: Set `DATABASE_URL` before you import `app.db`. The engine is made at import time.

**Impact:** HIGH. `app/db.py` creates the engine when you import it. A later change of the variable has no effect, and tests then run on the real `shop` database.
**Evidence:** `backend/app/db.py:6-8`, `backend/tests/conftest.py:3`, `backend/alembic/env.py:16-17`

**Incorrect (import first):**

```python
from app.db import engine
os.environ["DATABASE_URL"] = ".../shop_test"
```

**Correct (variable first, as `conftest.py` does):**

```python
import os

os.environ["DATABASE_URL"] = "postgresql+psycopg://shop:shop@localhost:5432/shop_test"

from app.db import SessionLocal, engine
```

## `config-backend-url`: Read the backend address from `BACKEND_URL`, with the default `http://localhost:8000`. Do not use a `NEXT_PUBLIC_` variable.

**Impact:** MEDIUM. The browser must not know the backend address. A `NEXT_PUBLIC_` variable would put it in the bundle and lead to direct calls and CORS.
**Evidence:** `frontend/next.config.ts:3`, `frontend/lib/api.ts:12-14`, `README.md:30`

**Incorrect (public variable):**

```ts
const base = process.env.NEXT_PUBLIC_API_URL;
```

**Correct (server-side variable with a local default):**

```ts
const backend = process.env.BACKEND_URL ?? "http://localhost:8000";
```

## Open

- No `.env.example`. Local credentials are in `docker-compose.yml` and in `DEFAULT_URL` in `backend/app/db.py`. Decide how production gets them.

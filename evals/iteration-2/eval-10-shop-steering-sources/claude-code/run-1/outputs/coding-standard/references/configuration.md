# Configuration

Where settings come from: environment variables, Docker and the Next.js config. For the test database read testing-standards.md.

| ID | Impact | Rule |
|---|---|---|
| `config-database-url` | HIGH | Read the database URL from `DATABASE_URL` in one place, with a local default |
| `config-backend-url-server-only` | HIGH | Keep `BACKEND_URL` server-only, and never give it a `NEXT_PUBLIC_` prefix |
| `config-compose-postgres-only` | MEDIUM | Let Docker run only Postgres |

## `config-database-url`: Read the database URL from `DATABASE_URL` in one place, with a local default

**Impact:** HIGH. The app, Alembic and the tests must reach the same database. A second URL in `alembic.ini` or in a test points a migration at the wrong database.

**Evidence:** `backend/app/db.py:6-8`, `backend/alembic/env.py:7`, `backend/alembic/env.py:16-17`, `backend/tests/conftest.py:3`

**Incorrect (a URL in two places):**

```python
engine = create_engine("postgresql+psycopg://localhost/shop")
```

**Correct (`db.py` owns `DEFAULT_URL`, and Alembic imports it; the tests set the variable before they import `app.db`):**

```python
engine = create_engine(os.environ.get("DATABASE_URL", DEFAULT_URL))
```

```python
from app.db import DEFAULT_URL, Base

def get_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_URL)
```

## `config-backend-url-server-only`: Keep `BACKEND_URL` server-only, and never give it a `NEXT_PUBLIC_` prefix

**Impact:** HIGH. A `NEXT_PUBLIC_` variable is inlined into the browser bundle. The browser would then call the backend directly, and the one-origin design is lost.

**Evidence:** `frontend/next.config.ts:3`, `frontend/lib/api.ts:12-14`, `README.md:26`, https://nextjs.org/docs/15/app/guides/environment-variables

**Incorrect (the backend address reaches the browser):**

```ts
const base = process.env.NEXT_PUBLIC_BACKEND_URL;
```

**Correct (the server reads `BACKEND_URL` with a default, and the browser uses `/api`):**

```ts
const backend = process.env.BACKEND_URL ?? "http://localhost:8000";
```

## `config-compose-postgres-only`: Let Docker run only Postgres

**Impact:** MEDIUM. The backend and the frontend run on the host, so the README steps work with a plain virtualenv and `npm`. The compose file has one job: the database and its test twin.

**Evidence:** `docker-compose.yml:1-16`, `db/init/create-test-db.sql:1`, `.specs/shop-core/requirements.md:12`

**Incorrect (an app service in the compose file):**

```yaml
services:
  backend:
    build: ./backend
```

**Correct (one `db` service, and an init script that creates `shop_test`):**

```yaml
services:
  db:
    image: postgres:17.4
    volumes:
      - ./db/init:/docker-entrypoint-initdb.d:ro
```

The user, password and database in the compose file are for local use only. Do not copy them to another environment.

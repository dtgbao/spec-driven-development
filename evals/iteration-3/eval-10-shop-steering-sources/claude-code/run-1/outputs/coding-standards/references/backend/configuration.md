# Backend configuration

Where the backend and Alembic read the database URL.
Read [frontend configuration](../frontend/configuration.md) for the frontend settings.

Applies to: `backend/app/db.py`, `backend/alembic/env.py`

| ID | Impact | Rule |
|---|---|---|
| `be-config-env-with-local-default` | HIGH | Read each setting from an environment variable, with a local development default |
| `be-config-one-default-url` | MEDIUM | Import `DEFAULT_URL` from `app.db`, and never copy the database URL |

## `be-config-env-with-local-default`: Read each setting from an environment variable, with a local development default (HIGH)

- A fixed URL can not point at `shop_test`, and a deploy can not override it.
- The default is the Docker database of `docker-compose.yml`, so `uvicorn` works with no setup.

**Incorrect (a fixed URL):**

```python
engine = create_engine("postgresql+psycopg://shop:shop@localhost:5432/shop")
```

**Correct (`backend/app/db.py`):**

```python
DEFAULT_URL = "postgresql+psycopg://shop:shop@localhost:5432/shop"

engine = create_engine(os.environ.get("DATABASE_URL", DEFAULT_URL))
```

## `be-config-one-default-url`: Import `DEFAULT_URL` from `app.db`, and never copy the database URL (MEDIUM)

- A copy drifts, and the migrations then run on another database than the app.

**Incorrect (a copied URL):**

```python
def get_url() -> str:
    return os.environ.get("DATABASE_URL", "postgresql+psycopg://shop:shop@localhost:5432/shop")
```

**Correct (`backend/alembic/env.py`):**

```python
from app.db import DEFAULT_URL, Base

def get_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_URL)
```

# Backend testing standards

How the tests in `backend/tests/` set up the database, sessions and names.
Read [frontend testing](../frontend/testing-standards.md) for the frontend suite.

Applies to: `backend/tests/**/*.py`

| ID | Impact | Rule |
|---|---|---|
| `be-test-real-postgres` | HIGH | Run backend tests on the real Postgres database `shop_test`, never on SQLite or a mock |
| `be-test-migrate-and-truncate` | HIGH | Migrate with Alembic once per session, and truncate every table before each test |
| `be-test-client-per-session` | MEDIUM | Use one `TestClient` for each guest session, because each client has its own cookie jar |
| `be-test-shared-fixtures` | MEDIUM | Take the client, the catalog and address Ada from the fixtures of `conftest.py` |
| `be-test-case-id` | MEDIUM | Start the name of a test that covers a spec case with `test_tc<N>_`, then the behavior |
| `be-test-readme-commands` | MEDIUM | Change `README.md` and `COMMANDS` in `test_readme.py` in the same change |

## `be-test-real-postgres`: Run backend tests on the real Postgres database `shop_test`, never on SQLite or a mock (HIGH)

- Row locks, `CHECK` constraints and two threads need real commits.
- A fake database passes tests that the real one fails.
- Set `DATABASE_URL` before the first `import app`, because `app.db` builds the engine at import time.

**Incorrect (an in-memory SQLite engine):**

```python
engine = create_engine("sqlite://")
```

**Correct (`backend/tests/conftest.py`):**

```python
import os

os.environ["DATABASE_URL"] = "postgresql+psycopg://shop:shop@localhost:5432/shop_test"

from app.db import SessionLocal, engine
```

## `be-test-migrate-and-truncate`: Migrate with Alembic once per session, and truncate every table before each test (HIGH)

- `create_all` skips the migrations, so a wrong migration goes unseen.
- Truncate with `RESTART IDENTITY`, so product IDs 1, 2 and 3 are the same in each test.

**Incorrect (tables made from the models):**

```python
Base.metadata.create_all(engine)
```

**Correct (`backend/tests/conftest.py`):**

```python
@pytest.fixture(scope="session", autouse=True)
def migrated():
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    command.upgrade(cfg, "head")


@pytest.fixture(autouse=True)
def clean_tables(migrated):
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
```

When you add a table, add it to `TABLES`.

## `be-test-client-per-session`: Use one `TestClient` for each guest session, because each client has its own cookie jar (MEDIUM)

- A test of one guest against another needs two cookies.
- Clearing the cookies of one client makes the test hard to read.

**Incorrect (one client, cookies cleared by hand):**

```python
client.cookies.clear()
assert client.get("/cart").json() == {"lines": []}
```

**Correct (`backend/tests/test_cart_add.py`):**

```python
with TestClient(app) as other:
    assert other.get("/cart").json() == {"lines": []}
```

## `be-test-shared-fixtures`: Take the client, the catalog and address Ada from the fixtures of `conftest.py` (MEDIUM)

- Every test then sees the same products: Coffee Mug (1), Tea Pot (2) and Water Jug (3).
- Tests that insert their own products break the ID constants such as `MUG, POT = 1, 2`.

**Incorrect (products built in the test):**

```python
def test_tc34_add_to_empty_cart(client):
    with SessionLocal() as db:
        db.add(Product(name="Mug", ...))
```

**Correct (`backend/tests/test_cart_add.py`):**

```python
def test_tc34_add_to_empty_cart(client, catalog):
    response = add(client, MUG)
    assert response.status_code == 200
```

## `be-test-case-id`: Start the name of a test that covers a spec case with `test_tc<N>_`, then the behavior (MEDIUM)

- The ID links the test to its case in the spec, so a reviewer finds the source of the test.
- A test with no spec case gets a plain behavior name.

**Incorrect (no case ID):**

```python
def test_checkout():
```

**Correct (`backend/tests/test_checkout.py`):**

```python
def test_tc49_checkout_records_order(client, catalog, ada):
```

## `be-test-readme-commands`: Change `README.md` and `COMMANDS` in `test_readme.py` in the same change (MEDIUM)

- `test_tc57_readme_lists_commands_in_order` reads the README.
- A changed or missing command fails the test.

**Incorrect (only the README changes):**

```
README.md:  uvicorn app.main:app --reload
```

**Correct (`backend/tests/test_readme.py`):**

```python
COMMANDS = [
    "docker compose up -d",
    "alembic upgrade head",
    "python -m app.seed",
    "uvicorn app.main:app",
    "npm run dev",
    "pytest",
    "npx vitest run",
]
```

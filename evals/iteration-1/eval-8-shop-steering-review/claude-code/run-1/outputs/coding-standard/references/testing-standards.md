# Testing standards

Test layout, test data and run commands. Error text that tests assert is in `error-handling.md`.

| ID | Impact | Rule |
|---|---|---|
| `test-real-database` | CRITICAL | Test backend code against real Postgres `shop_test`. Do not mock the database. Truncate all tables before each test. |
| `test-two-sessions` | HIGH | Test session isolation and races with two `TestClient` objects. Each has its own cookie jar. |
| `test-case-id-in-name` | MEDIUM | Start each test name with its TC number from the spec: `test_tc<N>_` in pytest, `"TC-<N>: ..."` in Vitest. |
| `test-shared-fixtures` | MEDIUM | Take test data from the shared fixtures: the `catalog` fixture and `ADA` in the backend, `tests/fixtures.ts` in the frontend. |
| `test-readme-commands` | LOW | When you change a run step, change `README.md` and `COMMANDS` in `test_readme.py` together. |

## `test-real-database`: Test backend code against real Postgres `shop_test`. Do not mock the database. Truncate all tables before each test.

**Impact:** CRITICAL. Row locks, `CHECK` constraints and thread races do not exist in a mock. A mock hides the bugs that matter.
**Evidence:** `backend/tests/conftest.py:3`, `backend/tests/conftest.py:33-36`, `.specs/shop-core/design.md:21`

**Incorrect (mocked session):**

```python
db = MagicMock()
db.get.return_value = Product(id=1, stock=0)
```

**Correct (real database, truncated before each test):**

```python
os.environ["DATABASE_URL"] = "postgresql+psycopg://shop:shop@localhost:5432/shop_test"

@pytest.fixture(autouse=True)
def clean_tables(migrated):
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
```

## `test-two-sessions`: Test session isolation and races with two `TestClient` objects. Each has its own cookie jar.

**Impact:** HIGH. One client keeps one cookie. It cannot prove that guest A does not see guest B.
**Evidence:** `backend/tests/test_cart_add.py`, `backend/tests/test_checkout.py`

**Incorrect (one client for both guests):**

```python
add(client, MUG)
assert client.get("/cart").json() == {"lines": []}  # same cookie: proves nothing
```

**Correct (second client, own cookie jar):**

```python
add(client, MUG)
with TestClient(app) as other:
    assert other.get("/cart").json() == {"lines": []}
```

## `test-case-id-in-name`: Start each test name with its TC number from the spec: `test_tc<N>_` in pytest, `"TC-<N>: ..."` in Vitest.

**Impact:** MEDIUM. The TC number links a test to the acceptance criterion in `.specs/`. Without it, a reviewer cannot trace coverage.
**Evidence:** `backend/tests/test_cart_add.py:12`, `frontend/tests/checkout-form.test.tsx`

**Incorrect (no TC number):**

```python
def test_add_to_empty_cart(client, catalog): ...
```

**Correct (TC number first):**

```python
def test_tc34_add_to_empty_cart(client, catalog): ...
```

```ts
it("TC-17: an empty street shows Required below Street", () => { ... });
```

## `test-shared-fixtures`: Take test data from the shared fixtures: the `catalog` fixture and `ADA` in the backend, `tests/fixtures.ts` in the frontend.

**Impact:** MEDIUM. The tests assert exact values: product IDs 1 to 3, "12.50", "$57.48". Private data breaks those values.
**Evidence:** `backend/tests/conftest.py:12-23`, `frontend/tests/fixtures.ts:3-14`

**Incorrect (new product data in the test):**

```ts
const p = { id: 7, name: "Mug", price: "12.5", stock: 5 };
```

**Correct (shared fixture):**

```ts
import { line, mug, teaPot } from "./fixtures";
formatUsd(cartTotal([line(mug, 1), line(teaPot, 2)])); // "$57.48"
```

## `test-readme-commands`: When you change a run step, change `README.md` and `COMMANDS` in `test_readme.py` together.

**Impact:** LOW. A test reads `README.md` and checks the run commands in order. A one-sided change fails the test.
**Evidence:** `backend/tests/test_readme.py:5-13`

**Incorrect (new step in the README only):**

```
uvicorn app.main:app --reload
```

**Correct (README and `COMMANDS` change together):**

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

## Open

- Property tests: `design.md` plans `fast-check` property tests and `fast-check` is installed. No property test exists yet.
- End-to-end tests: `@playwright/test` is installed and `vitest.config.ts` excludes `e2e/`. The folder `frontend/e2e/` does not exist yet.
- Coverage limit: none set.

# Testing standards

How tests are laid out, named and run in `backend/tests/` and `frontend/tests/`. The configs are `backend/pytest.ini` and `frontend/vitest.config.ts`.

| ID | Impact | Rule |
|---|---|---|
| `test-real-postgres` | HIGH | Run backend tests on the real `shop_test` database, and truncate the tables before each test |
| `test-run-once` | HIGH | Run the frontend tests with `vitest run`, never with bare `vitest` |
| `test-session-per-client` | MEDIUM | Use one `TestClient` for each shopper |
| `test-fixture-catalog` | MEDIUM | Build test data from the shared catalog fixture and the ID constants |
| `test-case-ids` | MEDIUM | Put the TC number of the design in the name of each test |
| `test-exact-error-body` | MEDIUM | Assert the whole error body, not only the status code |
| `test-frontend-seams` | MEDIUM | Test `lib/` as plain functions and components in jsdom, and leave pages to end-to-end tests |
| `test-race-barrier` | MEDIUM | Test a race with two clients, two threads and a `Barrier` |
| `test-readme-commands` | LOW | Change the README commands and `test_readme.py` together |

## `test-real-postgres`: Run backend tests on the real `shop_test` database, and truncate the tables before each test

**Impact:** HIGH. Row locks, `CHECK` constraints and parallel checkouts only act on real commits. A fake database passes tests that production fails.

**Evidence:** `backend/tests/conftest.py:3`, `backend/tests/conftest.py:23-36`, `.specs/shop-core/design.md:18`, https://fastapi.tiangolo.com/tutorial/testing/

**Incorrect (SQLite, or a rolled-back transaction):**

```python
engine = create_engine("sqlite://")
app.dependency_overrides[get_db] = override_get_db
```

**Correct (the env variable is set before `app.db` is imported, then `upgrade head` once, then a truncate before each test):**

```python
os.environ["DATABASE_URL"] = "postgresql+psycopg://.../shop_test"

import pytest
from app.db import SessionLocal, engine

@pytest.fixture(autouse=True)
def clean_tables(migrated):
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
```

Start the database with `docker compose up -d` first. Add a new table to `TABLES` in `conftest.py`, or its rows stay between tests.

## `test-run-once`: Run the frontend tests with `vitest run`, never with bare `vitest`

**Impact:** HIGH. Bare `vitest` starts watch mode in a terminal and never exits. An agent that runs it waits for ever.

**Evidence:** `frontend/package.json:9`, `README.md:43`, https://v3.vitest.dev/guide/cli.html

**Incorrect (watch mode):**

```
cd frontend && npx vitest
```

**Correct (one run; the backend suite is `cd backend && pytest`):**

```
cd frontend && npx vitest run
```

## `test-session-per-client`: Use one `TestClient` for each shopper

**Impact:** MEDIUM. Each `TestClient` has its own cookie jar, so it is one guest session. Setting the cookie by hand skips the code that makes the session.

**Evidence:** `backend/tests/test_cart_add.py:61-64`, `backend/tests/conftest.py:53-56`

**Incorrect (a second shopper by a copied cookie):**

```python
other = client.get("/cart", cookies={"session_id": client.cookies["session_id"]})
```

**Correct (the `client` fixture is shopper A, a new `TestClient` is shopper B):**

```python
with TestClient(app) as other:
    assert other.get("/cart").json() == {"lines": []}
```

## `test-fixture-catalog`: Build test data from the shared catalog fixture and the ID constants

**Impact:** MEDIUM. The tests and the design share three products: Coffee Mug (stock 5), Tea Pot (stock 2) and Water Jug (stock 0). A new product per test hides what a test relies on.

**Evidence:** `backend/tests/conftest.py:39-50`, `backend/tests/test_cart_add.py:5`, `frontend/tests/fixtures.ts:3-20`, `.specs/shop-core/design.md:318-322`

**Incorrect (a product made inside the test, and a bare ID):**

```python
def test_add(client):
    db.add(Product(name="X", ...))
    client.post("/cart/lines", json={"product_id": 1})
```

**Correct (the `catalog` fixture, and a named ID):**

```python
MUG, POT, JUG = 1, 2, 3

def test_tc34_add_to_empty_cart(client, catalog):
    response = add(client, MUG)
```

The frontend has the same three products and the address `ada` in `tests/fixtures.ts`. The seed tests do not use `catalog`: they call `seed(db)` on the empty tables.

## `test-case-ids`: Put the TC number of the design in the name of each test

**Impact:** MEDIUM. The TC number links a test to the criterion in `design.md`. Without it, nobody can tell which requirement a test proves.

**Evidence:** `backend/tests/test_cart_add.py:12`, `frontend/tests/cart-view.test.tsx:9`, `.specs/shop-core/design.md:333-445`

**Incorrect (a name with no TC number):**

```python
def test_add_to_cart():
```

**Correct (`test_tc<N>_<what happens>` in Python, `"TC-<N>: <what happens>"` in Vitest):**

```python
def test_tc37_no_stock_is_409(client, catalog):
```

```tsx
it("TC-14: shows the cart total", () => {
```

Backend files are `tests/test_<feature>.py` or `test_cart_<action>.py`. Frontend files are `tests/<component-in-kebab-case>.test.tsx`, or `<lib-module>.test.ts` for `lib/`.

## `test-exact-error-body`: Assert the whole error body, not only the status code

**Impact:** MEDIUM. The frontend shows the `detail` text. A changed message is a visible change, and a status-only test does not catch it.

**Evidence:** `backend/tests/test_cart_add.py:26-27`, `backend/tests/test_cart_add.py:32-33`

**Incorrect (only the status):**

```python
assert response.status_code == 409
```

**Correct (status and body; for a 422, assert that `loc` names the field):**

```python
assert response.status_code == 409
assert response.json() == {"detail": "not enough stock: Water Jug"}
```

## `test-frontend-seams`: Test `lib/` as plain functions and components in jsdom, and leave pages to end-to-end tests

**Impact:** MEDIUM. Vitest cannot render an async Server Component. A page test of the catalog fails or tests nothing.

**Evidence:** `frontend/vitest.config.ts:8-12`, `frontend/tests/money.test.ts:1-8`, `frontend/tests/cart-view.test.tsx:1-8`, `.specs/shop-core/design.md:328-331`, https://nextjs.org/docs/15/app/guides/testing/vitest

**Incorrect (render an async page in Vitest):**

```tsx
render(await CatalogPage({ searchParams: Promise.resolve({}) }));
```

**Correct (render one component with props, in jsdom, with Testing Library):**

```tsx
render(<CartView cart={{ lines: [line(teaPot, 2)] }} onQuantity={noop} onRemove={noop} />);
```

End-to-end tests belong in `frontend/e2e/`, which `vitest.config.ts` excludes. That folder does not exist yet. See `## Open` in `SKILL.md`.

## `test-race-barrier`: Test a race with two clients, two threads and a `Barrier`

**Impact:** MEDIUM. A race test that starts its threads one after the other proves nothing about the lock.

**Evidence:** `backend/tests/test_checkout.py:113-130`

**Incorrect (two requests in a row):**

```python
codes = [checkout(c, ada).status_code for c in clients]
```

**Correct (both threads wait at the barrier and then start together):**

```python
barrier = threading.Barrier(2)

def run(c):
    barrier.wait()
    codes.append(checkout(c, ada).status_code)

assert sorted(codes) == [201, 409]
```

## `test-readme-commands`: Change the README commands and `test_readme.py` together

**Impact:** LOW. A test reads `README.md` and checks that the run and test commands are there in order. A change to one without the other fails that test.

**Evidence:** `backend/tests/test_readme.py:5-22`, `README.md:7-43`

**Incorrect (a new command in the README only):**

```
npm run start:all
```

**Correct (the list in the test has the same command, in the same place):**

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

# Testing standards

The backend suite (pytest on Postgres) and the frontend suite (Vitest in jsdom). Test cases come from `.specs/shop-core/design.md`.

| ID | Impact | Rule |
|---|---|---|
| `test-real-postgres` | CRITICAL | Run backend tests on the real shop_test database, truncated before each test |
| `test-case-id` | HIGH | Name each test after its test case in design.md, as tcNN or TC-NN |
| `test-exact-refusal` | HIGH | Test a refusal with its status, its exact body and the unchanged state |
| `test-client-per-guest` | HIGH | Use one TestClient for each guest, and threads with a Barrier for a race |
| `test-frontend-component-files` | MEDIUM | Test one component or lib module in each frontend file, found by role, label or text, with shared fixtures |
| `test-readme-commands` | MEDIUM | Run the suites with pytest in backend/ and npx vitest run in frontend/, and keep the README in step |

## `test-real-postgres`: Run backend tests on the real shop_test database, truncated before each test

**Impact:** CRITICAL. Row locks, CHECK constraints and two threads need real commits, and SQLite or a mock cannot show them. `conftest.py` sets `DATABASE_URL` before it imports `app`, runs `alembic upgrade head` once, and truncates all tables before each test.

**Incorrect (an in-memory SQLite database):**

```python
os.environ["DATABASE_URL"] = "sqlite://"
```

**Correct (the test database in the same container):**

```python
os.environ["DATABASE_URL"] = "postgresql+psycopg://shop:shop@localhost:5432/shop_test"

@pytest.fixture(autouse=True)
def clean_tables(migrated):
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
```

## `test-case-id`: Name each test after its test case in design.md, as tcNN or TC-NN

**Impact:** HIGH. The ID ties the test to a requirement, so a reader finds why it exists. Backend: `test_tc34_add_to_empty_cart`. Frontend: `it("TC-13: a row shows ...")`. A new case gets the next ID in the design first.

**Incorrect (a name with no ID):**

```python
def test_add_works(client, catalog):
```

**Correct (the ID and the behavior):**

```python
def test_tc37_no_stock_is_409(client, catalog):
```

## `test-exact-refusal`: Test a refusal with its status, its exact body and the unchanged state

**Impact:** HIGH. The detail text is part of the contract, and a refusal must change nothing. Each refusal has one test for the answer and one for the state after it, such as TC-37 and TC-38.

**Incorrect (only a status):**

```python
def test_no_stock(client, catalog):
    assert add(client, JUG).status_code == 409
```

**Correct (the body, then the state):**

```python
def test_tc37_no_stock_is_409(client, catalog):
    response = add(client, JUG)
    assert response.status_code == 409
    assert response.json() == {"detail": "not enough stock: Water Jug"}


def test_tc38_no_stock_leaves_cart_empty(client, catalog):
    add(client, JUG)
    assert client.get("/cart").json() == {"lines": []}
```

## `test-client-per-guest`: Use one TestClient for each guest, and threads with a Barrier for a race

**Impact:** HIGH. Each `TestClient` has its own cookie jar, so it is one guest. A second client is a second guest. A race test starts the threads at one moment with `threading.Barrier`, and asserts that one wins.

**Incorrect (one client reused as two guests, or a sleep for timing):**

```python
client.cookies.clear()
time.sleep(0.1)
```

**Correct (a second client and a barrier):**

```python
with TestClient(app) as other:
    assert other.get("/cart").json() == {"lines": []}

barrier = threading.Barrier(2)
def run(c):
    barrier.wait()
    codes.append(checkout(c, ada).status_code)
```

## `test-frontend-component-files`: Test one component or lib module in each frontend file, found by role, label or text, with shared fixtures

**Impact:** MEDIUM. `frontend/tests/<kebab-name>.test.tsx` renders one component in jsdom. A query by role, label or text is how a shopper sees the page, and a test id is the last resort. The three products and the address Ada come from `tests/fixtures.ts`. Vitest names are imported from `vitest`.

**Incorrect (inline data and a test id):**

```tsx
render(<CartView cart={{ lines: [{ product_id: 2, name: "Tea Pot", unit_price: "22.49", quantity: 2, stock: 2 }] }} ... />);
screen.getByTestId("row-2");
```

**Correct (a fixture and a text query):**

```tsx
import { line, teaPot } from "./fixtures";

render(<CartView cart={{ lines: [line(teaPot, 2)] }} onQuantity={noop} onRemove={noop} />);
const row = screen.getByText("Tea Pot").closest("li") as HTMLElement;
```

## `test-readme-commands`: Run the suites with pytest in backend/ and npx vitest run in frontend/, and keep the README in step

**Impact:** MEDIUM. `test_readme.py` checks that `README.md` lists the setup and test commands in order. A change of a command changes the README and `COMMANDS` in the test together. `vitest run` is one run with no watch mode.

**Incorrect (a bare `vitest`, which watches):**

```text
cd frontend && npx vitest
```

**Correct (one run):**

```text
cd backend && pytest
cd frontend && npx vitest run
```

## Reference

- Testing Library, query priority: https://testing-library.com/docs/queries/about
- Vitest, command line: https://vitest.dev/guide/cli.html

# Testing standards

How tests are written and run in `frontend/` (Vitest, Testing Library) and `backend/` (pytest, FastAPI TestClient). For API dependencies see `references/configuration.md` and `references/data-access.md`.

| ID | Impact | Rule |
|---|---|---|
| `test-override-dependencies` | HIGH | Replace a FastAPI dependency in a test with `app.dependency_overrides`, and clear it after the test. |
| `test-dom-environment` | MEDIUM | Run a React component test in a DOM environment, not in the default `node` environment. |
| `test-query-by-role` | MEDIUM | Find elements with `getByRole` first, and use `getByTestId` last. |
| `test-run-commands` | MEDIUM | Run the frontend tests with `npm test` and the backend tests with `pytest` after you install the `test` extra. |

## `test-override-dependencies`: Replace a FastAPI dependency in a test with `app.dependency_overrides`, and clear it after the test.

**Impact:** HIGH. `Depends(get_session)` keeps a reference to the original function. A patch of the module name does not change what the route calls, so the test can reach the real database or the real settings.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/advanced/testing-dependencies/

**Incorrect (the route still calls the original function):**

```python
def test_list_bookings(client, monkeypatch):
    monkeypatch.setattr(deps, "get_session", fake_session)
    assert client.get("/bookings").status_code == 200
```

**Correct (the override replaces the dependency object that the route holds):**

```python
def test_list_bookings(client):
    app.dependency_overrides[get_session] = fake_session
    try:
        assert client.get("/bookings").status_code == 200
    finally:
        app.dependency_overrides = {}
```

## `test-dom-environment`: Run a React component test in a DOM environment, not in the default `node` environment.

**Impact:** MEDIUM. The Vitest default is `node`. A component test that renders into the DOM fails there with a missing `document`.

**Evidence:** user, 2026-12-16, `frontend/package.json:8`, https://v3.vitest.dev/config/

**Incorrect (default `node` environment):**

```ts
// bookings-list.test.tsx
import { render, screen } from '@testing-library/react'
render(<BookingsList bookings={[]} />) // no DOM here
```

**Correct (the file sets its environment with the docblock; `jsdom` or `happy-dom` is the choice of the team, see Open):**

```ts
// @vitest-environment jsdom
import { render, screen } from '@testing-library/react'
render(<BookingsList bookings={[]} />)
```

## `test-query-by-role`: Find elements with `getByRole` first, and use `getByTestId` last.

**Impact:** MEDIUM. A test that finds elements as a user does breaks when the behavior breaks, not when the markup moves. `getByTestId` hides a missing role or label.

**Evidence:** user, 2026-12-16, https://testing-library.com/docs/queries/about/#priority

**Incorrect (a test id when a role exists):**

```tsx
screen.getByTestId('submit-booking').click()
```

**Correct (the order of the docs: role, label text, placeholder, text, display value, alt text or title, test id):**

```tsx
screen.getByRole('button', { name: /book a table/i }).click()
```

## `test-run-commands`: Run the frontend tests with `npm test` and the backend tests with `pytest` after you install the `test` extra.

**Impact:** MEDIUM. The repository sets one command for each suite. Another entry point can use other options, and the test packages of the backend are in an extra, not in the runtime dependencies.

**Evidence:** `frontend/package.json:8`, `backend/pyproject.toml:15`, user, 2026-12-16

**Incorrect (bypasses the script; the `test` extra is missing):**

```bash
cd frontend && npx vitest
cd backend && pytest   # in an environment without pytest and httpx
```

**Correct (the commands of the manifests):**

```bash
cd frontend && npm test            # vitest run
cd backend && pip install -e ".[test]" && pytest
```

## Open

- Test layout: a `tests/` folder in `backend/`, and test files beside the component or in a `__tests__` folder in `frontend/`. No test exists yet.
- DOM environment: `jsdom` or `happy-dom`. Neither is in `frontend/package.json`. The Testing Library docs list `@testing-library/dom` as a peer dependency of `@testing-library/react`, and it is not in the manifest either.
- Coverage limit, fixtures and the test database (a real Postgres or a double): not decided.

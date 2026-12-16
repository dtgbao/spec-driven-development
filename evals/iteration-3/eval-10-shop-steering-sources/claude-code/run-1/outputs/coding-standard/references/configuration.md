# Configuration

Environment variables of the backend and the frontend. The test database setting is in `testing-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `config-database-url` | HIGH | Read the database URL only from DATABASE_URL, with the one default in db.py |
| `config-backend-url` | HIGH | Keep BACKEND_URL on the server: no NEXT_PUBLIC_ prefix, and never in browser code |

## `config-database-url`: Read the database URL only from DATABASE_URL, with the one default in db.py

**Impact:** HIGH. The app, Alembic and the tests must reach the same database by one setting. `app/db.py` holds `DEFAULT_URL` for local Docker. `alembic/env.py` imports it. The tests set `DATABASE_URL` to `shop_test` before they import `app`.

**Incorrect (a second URL in another module):**

```python
engine = create_engine("postgresql+psycopg://shop:shop@localhost:5432/shop")
```

**Correct (the same variable and the same default in both places):**

```python
# app/db.py
DEFAULT_URL = "postgresql+psycopg://shop:shop@localhost:5432/shop"
engine = create_engine(os.environ.get("DATABASE_URL", DEFAULT_URL))

# alembic/env.py
def get_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_URL)
```

## `config-backend-url`: Keep BACKEND_URL on the server: no NEXT_PUBLIC_ prefix, and never in browser code

**Impact:** HIGH. `BACKEND_URL` (default: the local backend on port 8000) is read in `next.config.ts` for the rewrite and in `lib/api.ts` for server components. The browser always calls `/api`, so it has one origin and no CORS.

**Incorrect (the backend address exposed to the browser):**

```ts
const response = await fetch(`${process.env.NEXT_PUBLIC_BACKEND_URL}/cart`, { credentials: "include" });
```

**Correct (the server reads the variable, the browser uses `/api`):**

```ts
function baseUrl(): string {
  return typeof window === "undefined" ? (process.env.BACKEND_URL ?? "http://localhost:8000") : "/api";
}
```

## Reference

- Next.js 15, environment variables: https://nextjs.org/docs/15/app/guides/environment-variables

# Deployment workflow

Local run, Docker and version pins. The repository has no CI and no Dockerfile yet.

| ID | Impact | Rule |
|---|---|---|
| `deploy-exact-pins` | HIGH | Pin each dependency and image to an exact version |
| `deploy-start-order` | HIGH | Start in this order: compose up, alembic upgrade head, seed, backend, frontend |
| `deploy-docker-only-postgres` | MEDIUM | Run only Postgres in Docker, with a healthcheck, and create the test database from db/init |

## `deploy-exact-pins`: Pin each dependency and image to an exact version

**Impact:** HIGH. A build gives the same result on each machine. Python uses `==` in `requirements.txt`, `package.json` has no `^` or `~`, and the Docker image has a full tag. A package that shadcn adds gets an exact version too.

**Incorrect (ranges and a floating tag):**

```text
fastapi>=0.115
"next": "^15.3.1"
image: postgres:latest
```

**Correct (exact versions):**

```text
fastapi==0.115.12
"next": "15.3.1"
image: postgres:17.4
```

## `deploy-start-order`: Start in this order: compose up, alembic upgrade head, seed, backend, frontend

**Impact:** HIGH. The schema comes only from Alembic, and the seed needs the tables. The README lists the order and a test checks it.

**Incorrect (the backend before the migration):**

```text
uvicorn app.main:app
alembic upgrade head
```

**Correct (the README order):**

```text
docker compose up -d
alembic upgrade head
python -m app.seed
uvicorn app.main:app
npm run dev
```

## `deploy-docker-only-postgres`: Run only Postgres in Docker, with a healthcheck, and create the test database from db/init

**Impact:** MEDIUM. The backend and the frontend run on the host. `docker-compose.yml` has one service, `db`, and `db/init/create-test-db.sql` is mounted into `/docker-entrypoint-initdb.d` to make `shop_test` beside `shop`.

**Incorrect (the app services added to compose):**

```yaml
services:
  db: ...
  backend:
    build: ./backend
```

**Correct (one database service with a healthcheck):**

```yaml
services:
  db:
    image: postgres:17.4
    volumes:
      - ./db/init:/docker-entrypoint-initdb.d:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U shop -d shop"]
```

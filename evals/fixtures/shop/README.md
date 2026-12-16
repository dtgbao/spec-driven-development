# Shop

A small guest shop: FastAPI and Postgres behind a Next.js frontend.

## Run

1. Start Postgres (creates `shop` and `shop_test`):

   ```
   docker compose up -d
   ```

2. Migrate and seed the database (from `backend/`, with `.venv` active):

   ```
   alembic upgrade head
   python -m app.seed
   ```

3. Start the backend on port 8000:

   ```
   uvicorn app.main:app
   ```

4. Start the frontend on port 3000 (from `frontend/`; `/api/*` proxies to `BACKEND_URL`, default `http://localhost:8000`):

   ```
   npm run dev
   ```

## Test

Backend (from `backend/`):

```
pytest
```

Frontend (from `frontend/`):

```
npx vitest run
```

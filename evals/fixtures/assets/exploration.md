# Exploration: asset-storage

**Test command:** none
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- There is no code. The repository has a README and two manifests. `README.md:8`
- Backend: Python 3.12, FastAPI 0.115.12, SQLAlchemy 2.0.40, Postgres with psycopg 3.2.6, Alembic 1.15.2. `backend/pyproject.toml:5`
- Backend tests: pytest 8.3.5 and httpx 0.28.1. `backend/pyproject.toml:15`
- Frontend: Next.js 15.3.1 App Router, React 19.1.0, Tailwind CSS 4.1.4, Vitest 3.1.2. `frontend/package.json:11`

## Why it is so
- The team pinned each version before the code starts, in the first commit.

## What the change can touch
- Nothing reads or writes an asset today. The change adds the first modules.

## Not answered by the code
- The queue, the bucket provider and the image and video tools. No manifest has them.
- Who signs the staff in. No module does it yet.

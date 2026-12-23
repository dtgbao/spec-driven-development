#!/usr/bin/env bash
# Start a separate shop: Postgres 55432, backend 8410, frontend 4310. RUN is a folder for the logs and the process ids.
set -euo pipefail
RUN=${1:?folder for the logs and the process ids}
ROOT=$(git rev-parse --show-toplevel)
mkdir -p "$RUN"
for port in 55432 8410 4310; do
  if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null; then echo "port $port is in use. Another run is open."; exit 1; fi
done
export DATABASE_URL=postgresql+psycopg://shop:shop@localhost:55432/shop
docker run -d --rm --name verify-shop-db -p 55432:5432 -e POSTGRES_USER=shop -e POSTGRES_PASSWORD=shop -e POSTGRES_DB=shop postgres:17.4 >/dev/null
cd "$ROOT/backend"
for _ in $(seq 60); do  # the first server of the image stops after its init scripts, so test the port of the host
  .venv/bin/python -c 'import os, psycopg; psycopg.connect(os.environ["DATABASE_URL"].replace("+psycopg", "")).close()' 2>/dev/null && break
  sleep 1
done
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed
nohup .venv/bin/uvicorn app.main:app --port 8410 >"$RUN/backend.log" 2>&1 &
echo $! >"$RUN/backend.pid"
cd "$ROOT/frontend"
BACKEND_URL=http://localhost:8410 nohup node node_modules/next/dist/bin/next dev -p 4310 >"$RUN/frontend.log" 2>&1 &
echo $! >"$RUN/frontend.pid"
for _ in $(seq 60); do
  curl -fs http://localhost:4310/api/products 2>/dev/null | grep -q 'Coffee Mug' && curl -fs http://localhost:4310/ >/dev/null && { echo "READY http://localhost:4310"; exit 0; }
  sleep 1
done
echo "NOT READY. Read $RUN/backend.log and $RUN/frontend.log"; exit 1

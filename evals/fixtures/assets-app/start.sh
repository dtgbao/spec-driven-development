#!/bin/sh
# Starts the whole app from a clean checkout. Ctrl+C stops it.
set -eu
cd "$(dirname "$0")"
set -a
. ./dev.env
set +a

uv sync --quiet
npm --prefix dashboard ci --no-audit --no-fund --silent
npm --prefix dashboard run build --silent
docker compose up --detach --quiet-pull

trap 'kill $(jobs -p) 2>/dev/null || true; wait; docker compose stop' EXIT
trap 'exit 0' INT TERM
.venv/bin/python -m assets.setup
.venv/bin/python -m assets.worker &
.venv/bin/python -m assets.web &
wait

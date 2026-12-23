#!/usr/bin/env bash
# Stop what launch.sh started. The evidence stays.
RUN=${1:?the folder that launch.sh used}
agent-browser --session verify-shop close 2>/dev/null
for name in frontend backend; do
  [ -f "$RUN/$name.pid" ] || continue
  pid=$(cat "$RUN/$name.pid")
  pkids=$(pgrep -P "$pid")
  kill "$pid" $pkids 2>/dev/null
  rm "$RUN/$name.pid"
done
docker stop verify-shop-db >/dev/null 2>&1
echo CLEAN

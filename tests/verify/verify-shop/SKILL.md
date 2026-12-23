---
name: verify-shop
description: Start the Shop web app and use it in a browser as a guest does, with evidence. Use to prove that a feature works in the running app, or to reproduce a bug in it. Not for writing tests.
---

# Verify Shop

**Surface:** web app at http://localhost:4310. **Tool:** agent-browser 0.38.2. **Fallback:** none.

The features and their steps are in [features/README.md](features/README.md).

`SKILL` is the folder of this file. `RUN` is a new folder outside the repository. `EVIDENCE` is the folder that the prompt gives.

## Launch

Needs: Docker, the dependencies in `backend/.venv` and `frontend/node_modules`.

```bash
$SKILL/scripts/launch.sh $RUN
```

The script starts Postgres in a container, runs the migrations and the seed, and starts the backend and the frontend.

**Ready:** the line `READY http://localhost:4310`. The first page then shows the products.

**Second instance:** the ports 55432, 8410 and 4310 are not the ports of a developer. Two runs at the same time are not possible: the script stops if a port is in use.

## Doctor

```bash
curl -s http://localhost:4310/api/products | grep -o '"name"' | wc -l
```

**Good:** 20. The frontend, the backend and the seed data work.

## Drive

Give each command the session `verify-shop`:

```bash
export AGENT_BROWSER_SESSION=verify-shop
agent-browser open http://localhost:4310/
agent-browser snapshot -i
agent-browser find label "Search" fill "mug"
agent-browser find role button click --name "Search"
agent-browser wait --url "**/?q=mug"
```

- Find an element by its role and name, or by its label. The app has no `data-testid`.
- There is no login. The cart belongs to a session cookie, so a closed browser starts with an empty cart.

## Evidence

Put all files in the `EVIDENCE` folder.

- Before and after: `agent-browser screenshot $EVIDENCE/<case>-before.png` and `agent-browser snapshot > $EVIDENCE/<case>-after.txt`
- Side effect: `docker exec verify-shop-db psql -U shop -d shop -c "<query>" > $EVIDENCE/<case>-db.txt`

## Cleanup

```bash
$SKILL/scripts/cleanup.sh $RUN
```

It closes the browser session, stops the two servers by process id, and removes the container with its data. The evidence stays.

## Helpers

- `scripts/launch.sh`: starts the app. Call: `$SKILL/scripts/launch.sh $RUN`
- `scripts/cleanup.sh`: stops what `launch.sh` started. Call: `$SKILL/scripts/cleanup.sh $RUN`

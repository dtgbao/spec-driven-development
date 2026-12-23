# Exploration: full-name

**Test command:** none
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- The staff start the app with `desk.sh`. It changes to its own folder and starts `python3 -m desk`. `desk.sh:4`
- `desk checkout` takes a member and an ISBN. `src/desk/__main__.py:47`
- `DESK_DATA` names the data file. Without it, the app uses `desk-data.json`, the data of the staff. `src/desk/store.py:12`

## Why it is so
- The reason of the rules: unknown.

## What the change can touch
- `desk.sh`, the only start of the app.
- `src/desk/__main__.py`: the arguments of each command.

## Not answered by the code
- none

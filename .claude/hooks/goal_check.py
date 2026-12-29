#!/usr/bin/env python3
"""SessionStart and Stop hook: ask Claude one time for the goal check of each new change in skills/ or agents/.

SessionStart saves a hash of each file. Stop compares the files with it, so a commit during the turn hides nothing.
At a change, Stop gives Claude one line and saves the new hashes. The corrections after this line give no second one.
"""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RULE = ".claude/rules/spec-goal.md"
FOLDERS = ("skills", "agents")


def git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return result.stdout if result.returncode == 0 else ""


def hashes(root):
    names = git(root, "ls-files", "-co", "--exclude-standard", "-z", "--", *FOLDERS).split("\0")
    return {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in names if n and (root / n).is_file()}


def not_committed(root):
    names = git(root, "diff", "--name-only", "-z", "HEAD", "--", *FOLDERS)
    names += git(root, "ls-files", "-o", "--exclude-standard", "-z", "--", *FOLDERS)
    return {n for n in names.split("\0") if n}


def main():
    event = json.load(sys.stdin)
    top = git(event["cwd"], "rev-parse", "--show-toplevel").strip()
    root = Path(top)
    if not top or not (root / RULE).is_file():
        return
    key = hashlib.sha256(f"{event['session_id']} {root}".encode()).hexdigest()[:16]
    saved = Path(tempfile.gettempdir()) / f"goal-check-{key}.json"
    now = hashes(root)
    if event["hook_event_name"] == "SessionStart":
        if not saved.is_file():  # a compaction in the middle of a turn must not hide its changes
            saved.write_text(json.dumps(now))
        return
    if saved.is_file():
        old = json.loads(saved.read_text())
        changed = {n for n in old.keys() | now.keys() if old.get(n) != now.get(n)}
    else:
        changed = not_committed(root)
    saved.write_text(json.dumps(now))
    if changed and not event.get("stop_hook_active"):
        text = f"Changed: {', '.join(sorted(changed))}. Check the diff, not the plan, against {RULE}. Correct what fails, then report the result."
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": text}}))


if __name__ == "__main__":
    main()

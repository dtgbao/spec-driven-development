"""Load the evals of each JSON file under cases/, for example cases/spec/requirements-first/tasks-gate.json.

A file holds the evals of one skill, or of one workflow gate of the spec skill. An eval id is unique over all files.
"base": ID takes the SHARED keys that the eval does not have from eval ID, for example the facts of the simulated user.
"""

import json
from pathlib import Path
from typing import Any

CASES = Path(__file__).resolve().parent / "cases"
SHARED = ("skill", "harnesses", "model", "effort", "agents", "user_facts", "start")


def load() -> dict[int, dict[str, Any]]:
    """Return each eval by its id. Stop if two evals have the same id."""
    evals: dict[int, dict[str, Any]] = {}
    for f in sorted(CASES.rglob("*.json")):
        for e in json.loads(f.read_text())["evals"]:
            if e["id"] in evals:
                raise SystemExit(f"{f.relative_to(CASES)}: eval id {e['id']} is also in another file")
            evals[e["id"]] = e
    for i, e in evals.items():
        if "base" in e:
            base = evals[e["base"]]
            evals[i] = {**{k: base[k] for k in SHARED if k in base}, **e}
    return evals

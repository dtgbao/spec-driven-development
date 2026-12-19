"""Load the evals of cases/<skill>.json. Each file holds the evals of one skill. An eval id is unique over all files."""
import json
from pathlib import Path
from typing import Any

CASES = Path(__file__).resolve().parent / "cases"


def load() -> dict[int, dict[str, Any]]:
    """Return each eval by its id. Stop if two evals have the same id."""
    evals: dict[int, dict[str, Any]] = {}
    for f in sorted(CASES.glob("*.json")):
        for e in json.loads(f.read_text())["evals"]:
            if e["id"] in evals:
                raise SystemExit(f"{f.name}: eval id {e['id']} is also in another file")
            evals[e["id"]] = e
    return evals

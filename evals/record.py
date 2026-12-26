#!/usr/bin/env python3
"""Record a session that a person drove, so that grade.py and benchmark.py can read it like a run of run.py.

Usage: record.py REPO ITERATION_DIR --eval ID [--run N]

REPO is the repository of the session. Claude Code keeps each session of REPO in ~/.claude/projects/<folder name of REPO>/, with one
file for each subagent. record.py reads the sessions that have a "/sdd:" prompt, from this prompt on. It writes the streams that
collect.py reads, one for each message of the user, and then calls collect.py. REPO can be at any gate: run record.py again later.
The code diff starts at the first commit of REPO, because a person can commit during the run.
A stream has no list of the denied tool requests, so the count of them is always 0.
"""

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

import cases
from collect import KINDS, collect
from run import name, played

PROJECTS = Path.home() / ".claude/projects"
START = "/sdd:"


def rows(file: Path) -> list[dict]:
    out = []
    for line in file.read_text(errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:  # the last line of a session that is still open
            continue
    return out


def blocks(row: dict) -> list[dict]:
    content = row["message"].get("content") or []
    return [{"type": "text", "text": content}] if isinstance(content, str) else content


def prompt(row: dict) -> str | None:
    """The words of the user in a user row. None: a tool result, a summary or a message of the harness."""
    kind = (row.get("origin") or {}).get("kind", "human")
    if row.get("type") != "user" or row.get("isMeta") or row.get("isCompactSummary") or kind != "human":
        return None
    if any(b.get("type") == "tool_result" for b in blocks(row)):
        return None
    text = "\n".join(b["text"] for b in blocks(row) if b.get("type") == "text")
    if command := re.search(r"<command-name>(.*?)</command-name>", text):
        args = re.search(r"<command-args>(.*?)</command-args>", text, re.DOTALL)
        return f"{command[1]} {args[1] if args else ''}".strip()
    text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.DOTALL)
    return text.strip() or None


def event(row: dict, parent: str | None) -> dict:
    keep = {k: row.get(k) for k in ("type", "message", "timestamp")}
    return {**keep, "message": {**row["message"], "content": blocks(row)}, "parent_tool_use_id": parent}


def subagents(folder: Path) -> list[dict]:
    """The events of the subagents of one session."""
    out = []
    for meta in folder.glob("subagents/**/agent-*.meta.json"):
        parent = json.loads(meta.read_text()).get("toolUseId")
        log = meta.with_name(meta.name.replace(".meta.json", ".jsonl"))
        if parent and log.is_file():
            out += [event(r, parent) for r in rows(log) if r.get("type") in ("user", "assistant")]
    return out


def usage(events: list[dict], costs: list[dict]) -> dict[str, Any]:
    """The totals of a session: the last cost row, or the tokens of the messages with no cost if the session is still open."""
    if costs:
        return {"total_cost_usd": costs[-1]["totalCostUSD"], "modelUsage": costs[-1]["modelUsage"]}
    messages = {e["message"].get("id"): e["message"] for e in events if e["type"] == "assistant"}
    models: dict[str, dict] = {}
    for m in messages.values():
        row = models.setdefault(m.get("model", ""), dict.fromkeys([key for key, _ in KINDS.values()], 0))
        for key, short in KINDS.values():
            row[key] += (m.get("usage") or {}).get(short) or 0
    return {"total_cost_usd": 0, "modelUsage": models}


def turns(session: Path) -> list[tuple[str, list[dict]]]:
    """(message of the user, events) for each turn, from the first "/sdd:" prompt."""
    found: list[tuple[str, list[dict]]] = []
    costs = []
    for r in rows(session):
        if r.get("type") == "cost-state":
            costs.append(r)
        if said := prompt(r):
            if found or said.startswith(START):
                found.append((said, []))
            continue
        if not found or r.get("isSidechain") or r.get("type") not in ("user", "assistant"):
            continue
        found[-1][1].append(event(r, None))
        given = r.get("toolUseResult")
        if isinstance(given, dict) and given.get("answers"):
            found[-1][1].append({"type": "eval_answer", "answers": given["answers"], "timestamp": r["timestamp"]})
    if not found:
        return []
    ends = [es[-1]["timestamp"] if es else "" for _, es in found]
    for e in subagents(session.with_suffix("")):  # an event goes into the first turn that ends after it
        k = next((n for n, end in enumerate(ends) if end >= e["timestamp"]), len(found) - 1)
        found[k][1].append(e)
    for _, es in found:
        es.sort(key=lambda e: e["timestamp"])  # stable: an answer stays after its result
    total = usage([e for _, es in found for e in es], costs)
    for _, es in found:
        texts = [
            b["text"]
            for e in es
            if e["type"] == "assistant" and not e["parent_tool_use_id"]
            for b in e["message"]["content"]
            if b["type"] == "text"
        ]
        es.append({"type": "result", "result": texts[-1] if texts else "", **total})
    return [(said, [{**e, "session_id": session.stem} for e in es]) for said, es in found]


def project(repo: Path) -> Path:
    return PROJECTS / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))


def record(repo: Path, iteration: Path, ev: dict, run: int = 1, folder: Path | None = None) -> dict:
    """FOLDER: the sessions of the repository. Default: its folder in ~/.claude/projects/."""
    sessions = [t for f in (folder or project(repo)).glob("*.jsonl") if (t := turns(f))]
    if not sessions:
        sys.exit(f"{folder or project(repo)} has no session with a {START} prompt.")
    sessions.sort(key=lambda t: next((e["timestamp"] for _, es in t for e in es if e.get("timestamp")), "~"))
    run_dir = iteration / name(ev) / "claude-code" / f"run-{run}"
    run_dir.mkdir(parents=True, exist_ok=True)
    (iteration / name(ev) / "eval_metadata.json").write_text(json.dumps(ev, indent=1, ensure_ascii=False) + "\n")
    work = Path(tempfile.mkdtemp(prefix="record-"))
    try:
        (work / name(ev)).symlink_to(repo.resolve(), target_is_directory=True)
        played_turns = []
        for said, events in (t for s in sessions for t in s):
            played_turns.append({"message": said, "session": events[-1]["session_id"]})
            log = work / f"{name(ev)}-{len(played_turns)}.jsonl"
            log.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events))
        (work / f"{name(ev)}.json").write_text(json.dumps({"turns": played_turns}))
        return collect(
            work,
            name(ev),
            run_dir,
            stages=played(played_turns),
            keep=ev.get("keep", ()),
            start_app=(ev["ports"][0], ev["start"]) if "start" in ev else None,
            from_first=True,
        )
    finally:
        shutil.rmtree(work)  # the link, not the repository


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("repo", type=Path)
    ap.add_argument("iteration", type=Path)
    ap.add_argument("--eval", type=int, required=True)
    ap.add_argument("--run", type=int, default=1)
    a = ap.parse_args()
    record(a.repo.resolve(), a.iteration.resolve(), cases.load()[a.eval], a.run)
    return 0


if __name__ == "__main__":
    sys.exit(main())

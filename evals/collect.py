#!/usr/bin/env python3
"""Copy one finished eval run from its work folder to its run folder.

Usage: collect.py WORK_DIR RUN RUN_DIR
RUN_DIR is <iteration>/eval-<id>-<name>/claude-code/run-<n>. collect.py writes RUN_DIR/timing.json and RUN_DIR/outputs/:
transcript.md (the conversation), summary.json, specs/ (the artifacts), coding-standards/ (if spec-steering wrote one),
verify-skill/ (each verify-<app> skill), adr/ (docs/adr of the repository), kept/ (the files of "keep" in the case, which Git can ignore), change.diff (the code) and turns/ (the full streams).
"""

import json
import re
import shutil
import subprocess
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any


def context(event: dict) -> int:
    u = event["message"].get("usage", {})
    return sum(u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def timing(out: Path) -> dict:
    """Sum the result events of the streams in out/turns/. The duration is the clock time from the first event to the last.

    duration_ms of a result event leaves out most of the wait for a background subagent. Use it only for a stream with no timestamps.
    """
    at: list[float] = []
    ms, tokens, cost, sessions = 0, 0, {}, set()
    turns = sorted((out / "turns").glob("*.jsonl"))
    for log in turns:
        for line in log.read_text().splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("timestamp"):
                at.append(datetime.fromisoformat(d["timestamp"]).timestamp())
            if d.get("type") == "result":
                ms += d.get("duration_ms", 0)
                u = d.get("usage", {})
                tokens += sum(
                    u.get(k, 0)
                    for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
                )
                cost[d.get("session_id")] = d.get("total_cost_usd", 0)  # the total of the session so far
                sessions.add(d.get("session_id"))
    if at:
        ms = round((max(at) - min(at)) * 1000)
    return {
        "total_tokens": tokens,
        "duration_ms": ms,
        "total_duration_seconds": round(ms / 1000, 1),
        "turns": len(turns),
        "sessions": len(sessions),
        "cost_usd": round(sum(cost.values()), 2),
    }


def copy_stream(src: Path, dst: Path) -> None:
    """Copy one stream with no control_response line: the reply to initialize holds the account email of the user."""
    with open(src) as i, open(dst, "w") as o:
        o.writelines(l for l in i if '"type":"control_response"' not in l.replace(" ", ""))


def question(q: dict) -> str:
    """One question of AskUserQuestion, for the transcript: the header, the question and the option labels."""
    options = "; ".join(o.get("label", "") for o in q.get("options") or [])
    return f"- **{q.get('header', '')}**: {q.get('question', '')} Options: {options}"


def left_running(repo: Path) -> list[str] | None:
    """The processes whose working folder is in the repository. The session ended, so a clean run has none. None: no lsof."""
    if not shutil.which("lsof"):
        return None
    out = subprocess.run(["lsof", "-w", "-a", "-d", "cwd", "-Fpcn"], capture_output=True, text=True, check=False).stdout
    found, pid, name, root = [], "", "", repo.resolve()
    for l in out.splitlines():
        if l[0] == "p":
            pid = l[1:]
        elif l[0] == "c":
            name = l[1:]
        elif l[0] == "n" and Path(l[1:]).is_relative_to(root):
            found.append(f"{pid} {name}")
    return found


def collect(work: Path, run: str, run_dir: Path, stages: list | None = None, keep: Sequence[str] = ()) -> dict:
    repo, target = work / run, run_dir / "outputs"
    shutil.rmtree(target, ignore_errors=True)
    (target / "turns").mkdir(parents=True)
    logs = sorted(work.glob(f"{run}-*.jsonl"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
    prompts = (
        json.loads((work / f"{run}.prompts.json").read_text())
        if (work / f"{run}.prompts.json").exists()
        else [t["message"] for t in json.loads((work / f"{run}.json").read_text())["turns"]]
    )
    text, rows, sessions = [f"# Transcript: {run}", ""], [], {}
    for n, (log, prompt) in enumerate(zip(logs, prompts), 1):
        copy_stream(log, target / "turns" / f"{n:02d}.jsonl")
        first, peak, agents, reply, cost, denied, sid, asked = 0, 0, [], "", 0, 0, None, []
        for line in log.read_text().splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            sid = d.get("session_id") or sid
            if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
                first = first or context(d)
                peak = max(peak, context(d))
                agents += [
                    b["input"].get("subagent_type", "").split(":")[-1]
                    for b in d["message"]["content"]
                    if b["type"] == "tool_use" and b["name"] in ("Agent", "Task")
                ]
                asked += [
                    question(q)
                    for b in d["message"]["content"]
                    if b["type"] == "tool_use" and b["name"] == "AskUserQuestion"
                    for q in b["input"].get("questions") or []
                ]
            if d.get("type") == "eval_answer":
                asked += [f"  - Answer: {a}" for a in (d.get("answers") or {}).values()]
            if d.get("type") == "result":
                reply, cost = d.get("result", ""), d.get("total_cost_usd", 0)
                denied += len(d.get("permission_denials") or [])
        sessions[sid] = cost
        rows.append(
            {
                "turn": n,
                "context_start": first,
                "context_peak": peak,
                "subagents": agents,
                "denied": denied,
                "session": sid,
            }
        )
        text += [
            f"## Turn {n}",
            "",
            f"**User:** {prompt}",
            "",
            f"*Main agent context: {peak:,} tokens. Subagents: {', '.join(agents) or 'none'}.*",
            "",
            *(["*Question tool:*", "", *asked, ""] if asked else []),
            reply,
            "",
        ]
    (target / "transcript.md").write_text("\n".join(text))
    if (repo / ".specs").is_dir():
        shutil.copytree(repo / ".specs", target / "specs", ignore=shutil.ignore_patterns(".lock"))
    drafts = [repo / "coding-standards-draft"] + [
        repo / d / "coding-standards" for d in (".claude/skills", ".agents/skills", ".github/skills")
    ]
    for skill in drafts:
        if (skill / "SKILL.md").is_file():  # the result of spec-steering
            shutil.copytree(skill, target / "coding-standards")
            break
    for skill in (
        p.parent
        for d in (".claude/skills", ".agents/skills", ".github/skills")
        for p in repo.glob(f"{d}/verify-*/SKILL.md")
    ):
        shutil.copytree(skill, target / "verify-skill" / skill.name, dirs_exist_ok=True)
    if (repo / "docs/adr").is_dir():
        shutil.copytree(repo / "docs/adr", target / "adr")
    for f in keep:
        if (repo / f).is_file():
            (target / "kept" / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(repo / f, target / "kept" / f)
    left = left_running(repo)  # before the test commands below
    has_head = (
        subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=repo, capture_output=True, check=False).returncode
        == 0
    )
    if has_head:  # an empty repository has no code to compare. .gitignore keeps out the dependencies
        paths = ["--", ".", ":(exclude).specs", ":(exclude)coding-standards-draft"]
        subprocess.run(["git", "add", "-N", *paths], cwd=repo, check=True)
        (target / "change.diff").write_text(
            subprocess.run(
                ["git", "diff", "HEAD", *paths], cwd=repo, capture_output=True, text=True, check=False
            ).stdout
        )
    found = list((repo / ".specs").glob("*/.flow/state.json")) + list((repo / ".specs").glob("*/state.json"))
    tasks = list((repo / ".specs").glob("*/tasks.md"))
    state: dict[str, Any]
    if found:
        state = json.loads(found[0].read_text())
    elif tasks:  # a done run deletes .flow/. The final task has the full suite
        state = {
            "workflow": None,
            "phase": "done",
            "status": "done",
            "test_commands": re.findall(r'"verify": "([^"]+)"', tasks[0].read_text())[-1:],
        }
    else:  # no spec, for example a spec-steering session only
        state = {"workflow": None, "phase": None, "status": None}
    commands = state.get("test_commands") or ([state["test_command"]] if state.get("test_command") else [])
    runs = [subprocess.run(c, shell=True, cwd=repo, capture_output=True, text=True, check=False) for c in commands]
    suite = {
        "exit": max((r.returncode for r in runs), default=None),  # None: no suite yet
        "tail": [l for r in runs for l in r.stderr.strip().splitlines()[-3:]],
    }
    body = {
        "workflow": state["workflow"],
        "phase": state["phase"],
        "status": state["status"],
        "full_suite": suite,
        "left_running": left,
        "peak_context": max(r["context_peak"] for r in rows),
        "sessions": len(sessions),
        "cost_usd": round(sum(sessions.values()), 2),
        "turns": rows,
    }
    (target / "summary.json").write_text(json.dumps(body, indent=1) + "\n")
    t = timing(target) | ({"stages": stages} if stages is not None else {})
    (run_dir / "timing.json").write_text(json.dumps(t, indent=1) + "\n")
    print(run, {k: v for k, v in body.items() if k != "turns"})
    return body


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    collect(Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]).resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())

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

from start import start


def context(event: dict) -> int:
    u = event["message"].get("usage", {})
    return sum(u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def refused(event: dict) -> set[str]:
    """The IDs of the denied tool requests of an event. The end of a turn at a question of the user is not one.
    A result event has no request of a background subagent. So each request to the driver counts too: it denies all of them."""
    denied = event.get("permission_denials") or [] if event.get("type") == "result" else []
    request = event.get("request") or {}
    if event.get("type") == "control_request" and request.get("subtype") == "can_use_tool":
        denied = [{"tool_use_id": event.get("request_id"), **request}]
    return {d.get("tool_use_id") or json.dumps(d) for d in denied if d.get("tool_name") != "AskUserQuestion"}


PAUSE = 600
LOCKS = ("package-lock.json", "pnpm-lock.yaml", "uv.lock")  # generated files, too long for the judge
KINDS = {  # the token counts of a result event: its "modelUsage" key, and its "usage" key
    "input": ("inputTokens", "input_tokens"),
    "output": ("outputTokens", "output_tokens"),
    "cache_write": ("cacheCreationInputTokens", "cache_creation_input_tokens"),
    "cache_read": ("cacheReadInputTokens", "cache_read_input_tokens"),
}


def timing(out: Path) -> dict:
    """Read the result events of the streams in out/turns/. The duration is the clock time from the first event to the last.
    It leaves out a pause of more than PAUSE seconds between two turns: the wait for a usage limit before run.py --resume.

    duration_ms of a result event leaves out most of the wait for a background subagent. Use it only for a stream with no timestamps.
    The tokens and the cost include the subagents. They come from "modelUsage" and "total_cost_usd", which hold the total of
    the session so far, so the last event of each session counts. "usage" holds only the main agent, for one turn.
    The cost is the estimate of Claude Code at the list prices of the API. The simulated user is not in a stream.
    """
    at: list[float] = []
    waited, end = 0.0, None
    ms, main, cost, models = 0, 0, {}, {}
    spans: dict[str, list[float]] = {}
    paused: dict[str, float] = {}  # the wait inside each session
    sid = None
    turns = sorted((out / "turns").glob("*.jsonl"))
    for log in turns:
        start = len(at)
        for line in log.read_text().splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            sid = d.get("session_id")
            if d.get("timestamp"):
                at.append(datetime.fromisoformat(d["timestamp"]).timestamp())
                if sid:
                    spans.setdefault(sid, []).append(at[-1])
            if d.get("type") == "result":
                ms += d.get("duration_ms", 0)
                u = d.get("usage", {})
                main += sum(u.get(k, 0) for _, k in KINDS.values())
                cost[sid] = d.get("total_cost_usd", 0)
                models[sid] = d.get("modelUsage") or {}
        if at[start:]:
            pause = min(at[start:]) - end if end else 0
            waited += pause if pause > PAUSE else 0
            end = max(at[start:])
            if pause > PAUSE and sid in paused:
                paused[sid] += pause
            elif sid:
                paused.setdefault(sid, 0.0)
    if at:
        ms = round((max(at) - min(at) - waited) * 1000)
    by_model: dict[str, dict] = {}
    for usage in models.values():
        for model, u in usage.items():
            row = by_model.setdefault(model, {**dict.fromkeys(KINDS, 0), "cost_usd": 0.0})
            for kind, (key, _) in KINDS.items():
                row[kind] += u.get(key, 0)
            row["cost_usd"] = round(row["cost_usd"] + u.get("costUSD", 0), 4)
    tokens = {k: sum(row[k] for row in by_model.values()) for k in KINDS}
    return {
        "total_tokens": sum(tokens.values()) or main,  # an old stream has no modelUsage
        "main_agent_tokens": main,
        "tokens": tokens,
        "by_model": by_model,
        "by_session": [
            {
                "seconds": round(max(spans[s]) - min(spans[s]) - paused.get(s, 0), 1) if s in spans else None,
                "tokens": sum(u.get(k, 0) for u in models[s].values() for k, _ in KINDS.values()),
                "cost_usd": round(cost[s], 2),
            }
            for s in cost
        ],
        "duration_ms": ms,
        "total_duration_seconds": round(ms / 1000, 1),
        "turns": len(turns),
        "sessions": len(cost),
        "cost_usd": round(sum(cost.values()), 2),
    }


def copy_stream(src: Path, dst: Path) -> None:
    """Copy one stream with no control_response line: the reply to initialize holds the account email of the user."""
    with open(src) as i, open(dst, "w") as o:
        o.writelines(l for l in i if '"type":"control_response"' not in l.replace(" ", ""))


def question(q: dict) -> str:
    """One question of AskUserQuestion, for the transcript: the header, the question and the options."""
    options = "; ".join(
        f"{o.get('label', '')} ({o['description']})" if o.get("description") else o.get("label", "")
        for o in q.get("options") or []
    )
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


def collect(
    work: Path,
    run: str,
    run_dir: Path,
    stages: list | None = None,
    keep: Sequence[str] = (),
    start_app: tuple[int, str] | None = None,
    from_first: bool = False,
) -> dict:
    """START_APP: the port and the command, for start.py. Only a run that is done gets this check.
    FROM_FIRST: change.diff starts at the first commit, not at HEAD, for a run that has commits."""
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
        first, peak, agents, reply, cost, denied, sid, asked, said = 0, 0, [], "", 0, set(), None, [], []
        for line in log.read_text().splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            sid = d.get("session_id") or sid
            denied |= refused(d)
            if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
                first = first or context(d)
                peak = max(peak, context(d))
                agents += [
                    b["input"].get("subagent_type", "").split(":")[-1]
                    for b in d["message"]["content"]
                    if b["type"] == "tool_use" and b["name"] in ("Agent", "Task")
                ]
                for b in d["message"]["content"]:
                    if b["type"] == "text":
                        said.append(b["text"])
                    if b["type"] == "tool_use" and b["name"] == "AskUserQuestion":
                        # The text before a question is not in the last reply: for example the table of the approaches
                        asked += [*said, "", "*Question tool:*", "", *map(question, b["input"].get("questions") or [])]
                        said = []
            if d.get("type") == "eval_answer":
                asked += [*(f"  - Answer: {a}" for a in (d.get("answers") or {}).values()), ""]
            if d.get("type") == "eval_stop":
                asked += ["  - No answer. The eval stops here, because the gate is open.", ""]
            if d.get("type") == "result":
                reply, cost = d.get("result", ""), d.get("total_cost_usd", 0)
        sessions[sid] = cost
        rows.append(
            {
                "turn": n,
                "context_start": first,
                "context_peak": peak,
                "subagents": agents,
                "denied": len(denied),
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
            *asked,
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
        paths += [f":(exclude,glob)**/{f}" for f in LOCKS]
        subprocess.run(["git", "add", "-N", *paths], cwd=repo, check=True)
        first = ["git", "rev-list", "--max-parents=0", "HEAD"]
        base = subprocess.run(first, cwd=repo, capture_output=True, text=True, check=True).stdout.split()[-1]
        (target / "change.diff").write_text(
            subprocess.run(
                ["git", "diff", base if from_first else "HEAD", *paths],
                cwd=repo,
                capture_output=True,
                text=True,
                check=False,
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
        **({"start": start(repo, *start_app)} if start_app and state["phase"] == "done" else {}),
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

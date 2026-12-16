#!/usr/bin/env python3
"""Copy one finished eval from its work folder to evals/<target>/.

Usage: collect.py WORK_DIR RUN TARGET
Writes transcript.md (the conversation), summary.json, specs/ (the artifacts), coding-standard/ (if spec-steering wrote one),\nchange.diff (the code) and turns/ (the full streams).
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def context(event: dict) -> int:
    u = event["message"].get("usage", {})
    return sum(u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))



def main() -> int:
    work, run, target = Path(sys.argv[1]).resolve(), sys.argv[2], HERE / sys.argv[3]
    repo = work / run
    shutil.rmtree(target, ignore_errors=True)
    (target / "turns").mkdir(parents=True)
    logs = sorted(work.glob(f"{run}-*.jsonl"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
    prompts = json.loads((work / f"{run}.prompts.json").read_text()) if (work / f"{run}.prompts.json").exists() else \
        [t["message"] for t in json.loads((work / f"{run}.json").read_text())["turns"]]
    text, rows, sessions = [f"# Transcript: {sys.argv[3]}", ""], [], {}
    for n, (log, prompt) in enumerate(zip(logs, prompts), 1):
        shutil.copy(log, target / "turns" / f"{n:02d}.jsonl")
        first, peak, agents, reply, cost, denied, sid = 0, 0, [], "", 0, 0, None
        for line in open(log):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            sid = d.get("session_id") or sid
            if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
                first = first or context(d)
                peak = max(peak, context(d))
                agents += [b["input"].get("subagent_type", "").split(":")[-1] for b in d["message"]["content"]
                           if b["type"] == "tool_use" and b["name"] in ("Agent", "Task")]
            if d.get("type") == "result":
                reply, cost = d.get("result", ""), d.get("total_cost_usd", 0)
                denied += len(d.get("permission_denials") or [])
        sessions[sid] = cost
        rows.append({"turn": n, "context_start": first, "context_peak": peak, "subagents": agents, "denied": denied, "session": sid})
        text += [f"## Turn {n}", "", f"**User:** {prompt}", "", f"*Main agent context: {peak:,} tokens. Subagents: {', '.join(agents) or 'none'}.*", "", reply, ""]
    (target / "transcript.md").write_text("\n".join(text))
    shutil.copytree(repo / ".specs", target / "specs", ignore=shutil.ignore_patterns(".lock"))
    for skill in (repo / d / "coding-standard" for d in (".claude/skills", ".agents/skills", ".github/skills")):
        if (skill / "SKILL.md").is_file():  # the result of spec-steering
            shutil.copytree(skill, target / "coding-standard")
            break
    paths = [p for p in ("src", "tests") if (repo / p).exists()]
    has_head = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=repo, capture_output=True).returncode == 0
    if paths and has_head:  # an empty repository has no code to compare
        subprocess.run(["git", "add", "-N", *paths], cwd=repo, check=True)
        (target / "change.diff").write_text(subprocess.run(["git", "diff", "HEAD", "--", *paths], cwd=repo, capture_output=True, text=True).stdout)
    found = list((repo / ".specs").glob("*/.flow/state.json"))
    if found:
        state = json.loads(found[0].read_text())
    else:  # a done run deletes .flow/. The final task has the full suite
        tasks = next((repo / ".specs").glob("*/tasks.md")).read_text()
        state = {"workflow": None, "phase": "done", "status": "done", "test_commands": re.findall(r'"verify": "([^"]+)"', tasks)[-1:]}
    commands = state.get("test_commands") or ([state["test_command"]] if state.get("test_command") else [])
    runs = [subprocess.run(c, shell=True, cwd=repo, capture_output=True, text=True) for c in commands]
    suite = {"exit": max((r.returncode for r in runs), default=None),  # None: no suite yet
             "tail": [l for r in runs for l in r.stderr.strip().splitlines()[-3:]]}
    body = {"workflow": state["workflow"], "phase": state["phase"], "status": state["status"],
            "full_suite": suite,
            "peak_context": max(r["context_peak"] for r in rows), "sessions": len(sessions),
            "cost_usd": round(sum(sessions.values()), 2), "turns": rows}
    (target / "summary.json").write_text(json.dumps(body, indent=1) + "\n")
    print(sys.argv[3], {k: v for k, v in body.items() if k != "turns"})
    return 0


if __name__ == "__main__":
    sys.exit(main())

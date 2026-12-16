#!/usr/bin/env python3
"""Play one user turn of an eval in a real Claude Code session.

Usage: run_turn.py WORK_DIR RUN "message" [--new-session] [--services]
--model=X and --effort=Y (or EVAL_MODEL and EVAL_EFFORT) set the main agent. Defaults: sonnet, and the effort of the harness.
--allow=RULE adds one permission rule, for example --allow="Write(.claude/skills/**)". Claude Code protects .claude/.
WORK_DIR gets RUN/ (a repository of the fixture app), RUN-N.jsonl (one stream for each turn) and RUN.json (the totals).
The flags turn off the user plugins for this session only, and the sandbox keeps writes in the repository.
--services lets the sandbox reach the package registries, Docker and localhost, for an app with a database in Docker.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
SETTINGS = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False}}
HOME = Path.home()
SERVICES = {  # for this eval session only
    "network": {"allowedDomains": ["registry.npmjs.org", "pypi.org", "files.pythonhosted.org", "registry-1.docker.io", "*.docker.io"],
                "allowLocalBinding": True,  # the tests reach Postgres on localhost
                "allowUnixSockets": [str(HOME / ".docker/run/docker.sock"), "/var/run/docker.sock"]},  # spec.py runs docker compose
    "filesystem": {"allowWrite": [str(HOME / ".npm"), str(HOME / ".cache"), str(HOME / "Library/Caches"), str(HOME / ".docker")]},
}


def context(event: dict) -> int:
    u = event["message"].get("usage", {})
    return sum(u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def settings() -> dict:
    if "--services" not in sys.argv:
        return SETTINGS
    return {"sandbox": {**SETTINGS["sandbox"], **SERVICES}}


def main() -> int:
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith(("--model=", "--effort=")))
    allow = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--allow=")]
    args = [a for a in sys.argv[1:] if a not in ("--new-session", "--services") and not a.startswith(("--model=", "--effort=", "--allow="))]
    if len(args) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    work, run, message = Path(args[0]).resolve(), args[1], args[2]
    work.mkdir(parents=True, exist_ok=True)
    repo, meta = work / run, work / f"{run}.json"
    if not repo.is_dir():
        subprocess.run([sys.executable, str(PLUGIN / "fixture/make_repo.py"), str(repo)], check=True, stdout=subprocess.DEVNULL)
    m = json.loads(meta.read_text()) if meta.exists() else {"turns": []}
    session = None if "--new-session" in sys.argv or not m["turns"] else m["turns"][-1]["session"]
    command = ["claude", "-p", "--model", opts.get("model") or os.environ.get("EVAL_MODEL", "sonnet"), "--plugin-dir", str(PLUGIN), "--setting-sources", "project", "--strict-mcp-config",
               "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--settings", json.dumps(settings()),
               "--allowedTools", ",".join(["Bash", "Read", "Write", "Edit", "Glob", "Grep", "Agent", "Task", "Skill", *allow])]
    effort = opts.get("effort") or os.environ.get("EVAL_EFFORT")
    if effort:
        command += ["--effort", effort]
    command += (["--resume", session] if session else []) + ["--", message]
    log = work / f"{run}-{len(m['turns']) + 1}.jsonl"
    with open(log, "w") as f:
        subprocess.run(command, cwd=repo, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
    turn = {"message": message, "session": session, "peak_context": 0, "subagents": [], "cost_usd_session": 0, "denied": 0, "reply": ""}
    for line in open(log):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        turn["session"] = d.get("session_id") or turn["session"]
        if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
            turn["peak_context"] = max(turn["peak_context"], context(d))
            turn["subagents"] += [b["input"].get("subagent_type") for b in d["message"]["content"]
                                  if b["type"] == "tool_use" and b["name"] in ("Agent", "Task")]
        if d.get("type") == "result":
            turn.update(reply=d.get("result", ""), cost_usd_session=round(d.get("total_cost_usd", 0), 2))
            turn["denied"] += len(d.get("permission_denials") or [])
    m["turns"].append(turn)
    meta.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    print(f"== {run} turn {len(m['turns'])} context={turn['peak_context']} cost={turn['cost_usd_session']} agents={turn['subagents']} denied={turn['denied']}")
    print(turn["reply"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Play one user turn of an eval in a real Claude Code session.

Usage: run_turn.py WORK_DIR RUN "message" [--new-session] [--services] [--web]
--model=X and --effort=Y (or EVAL_MODEL and EVAL_EFFORT) set the main agent. Defaults: sonnet, and the effort of the harness.
--allow=RULE adds one permission rule, for example --allow="Write(.claude/skills/**)". Claude Code protects .claude/.
WORK_DIR gets RUN/ (a repository of the lending fixture), RUN-N.jsonl (one stream for each turn) and RUN.json (the totals).
The flags turn off the user plugins for this session only, and the sandbox keeps writes in the repository.
--services lets the sandbox reach the package registries, Docker and localhost, for an app with a database in Docker.
--web lets the sandbox reach skills.sh, and allows WebFetch, for spec-steering: it reads the official docs.
run.py imports play() to run the evals of evals.json.
Keep WORK_DIR outside this plugin: Claude Code reads each CLAUDE.md above the working folder.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SETTINGS = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False}}
HOME = Path.home()
WEB = ["skills.sh"]
SERVICES = {  # for this eval session only
    "network": {"allowedDomains": ["registry.npmjs.org", "pypi.org", "files.pythonhosted.org", "registry-1.docker.io", "*.docker.io"],
                "allowLocalBinding": True,  # the tests reach Postgres on localhost
                "allowUnixSockets": [str(HOME / ".docker/run/docker.sock"), "/var/run/docker.sock"]},  # spec.py runs docker compose
    "filesystem": {"allowWrite": [str(HOME / ".npm"), str(HOME / ".cache"), str(HOME / "Library/Caches"), str(HOME / ".docker")]},
}


def context(event: dict) -> int:
    u = event["message"].get("usage", {})
    return sum(u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def settings(services: bool, web: bool = False) -> dict:
    sandbox = {**SETTINGS["sandbox"], **(SERVICES if services else {})}
    if web:  # steering.py skills searches skills.sh. WebFetch reads the docs outside the sandbox
        net = sandbox.get("network", {})
        sandbox["network"] = {**net, "allowedDomains": [*net.get("allowedDomains", []), *WEB]}
    return {"sandbox": sandbox}


def make_repo(repo: Path, fixture: str = "lending") -> None:
    """Make RUN/: an empty Git repository, or a fixture of make_repo.py (lending, fresh, shop)."""
    if fixture == "empty":
        repo.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    else:
        subprocess.run([sys.executable, str(FIXTURES / "make_repo.py"), str(repo), fixture], check=True, stdout=subprocess.DEVNULL)


def play(work: Path, run: str, message: str, *, new_session: bool = False, services: bool = False, web: bool = False,
         model: str | None = None, effort: str | None = None, allow: list[str] = (), fixture: str = "lending",
         timeout: float | None = None) -> dict:
    """Send one user message. Return the turn record that RUN.json keeps. After TIMEOUT seconds, raise subprocess.TimeoutExpired."""
    work.mkdir(parents=True, exist_ok=True)
    repo, meta = work / run, work / f"{run}.json"
    if not repo.is_dir():
        make_repo(repo, fixture)
    m = json.loads(meta.read_text()) if meta.exists() else {"turns": []}
    session = None if new_session or not m["turns"] else m["turns"][-1]["session"]
    command = ["claude", "-p", "--model", model or os.environ.get("EVAL_MODEL", "sonnet"), "--plugin-dir", str(PLUGIN), "--setting-sources", "project", "--strict-mcp-config",
               "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--settings", json.dumps(settings(services, web)),
               "--allowedTools", ",".join(["Bash", "Read", "Write", "Edit", "Glob", "Grep", "Agent", "Task", "Skill", *(["WebFetch"] if web else []), *allow])]
    effort = effort or os.environ.get("EVAL_EFFORT")
    if effort:
        command += ["--effort", effort]
    command += (["--resume", session] if session else []) + ["--", message]
    log = work / f"{run}-{len(m['turns']) + 1}.jsonl"
    with open(log, "w") as f:
        subprocess.run(command, cwd=repo, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, timeout=timeout)
    turn = {"message": message, "session": session, "peak_context": 0, "subagents": [], "cost_usd_session": 0, "denied": 0, "reply": "",
            "error": None, "model": None, "models": {}}
    for line in open(log):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        turn["session"] = d.get("session_id") or turn["session"]
        if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
            turn["peak_context"] = max(turn["peak_context"], context(d))
            if d["message"].get("model"):
                turn["models"][d["message"]["model"]] = turn["models"].get(d["message"]["model"], 0) + 1
                turn["model"] = max(turn["models"], key=turn["models"].get)  # the main model; the harness also calls a small one
            turn["subagents"] += [b["input"].get("subagent_type") for b in d["message"]["content"]
                                  if b["type"] == "tool_use" and b["name"] in ("Agent", "Task")]
        if d.get("type") == "result":
            turn.update(reply=d.get("result", ""), cost_usd_session=round(d.get("total_cost_usd", 0), 2))
            turn["denied"] += len(d.get("permission_denials") or [])
            if d.get("is_error"):
                turn["error"] = (d.get("subtype") or "error") + ": " + str(d.get("result", ""))[:200]
    if not any('"type":"result"' in l or '"type": "result"' in l for l in open(log)):
        turn["error"] = "no result event: " + log.read_text(errors="replace")[-200:]
    m["turns"].append(turn)
    meta.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    print(f"== {run} turn {len(m['turns'])} context={turn['peak_context']} cost={turn['cost_usd_session']} agents={turn['subagents']} denied={turn['denied']}", flush=True)
    return turn


def main() -> int:
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith(("--model=", "--effort=")))
    allow = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--allow=")]
    args = [a for a in sys.argv[1:] if a not in ("--new-session", "--services", "--web") and not a.startswith(("--model=", "--effort=", "--allow="))]
    if len(args) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    turn = play(Path(args[0]).resolve(), args[1], args[2], new_session="--new-session" in sys.argv, services="--services" in sys.argv, web="--web" in sys.argv,
                model=opts.get("model"), effort=opts.get("effort"), allow=allow)
    print(turn["reply"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

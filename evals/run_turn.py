#!/usr/bin/env python3
"""Play one user turn of an eval in a real Claude Code session.

Usage: run_turn.py WORK_DIR RUN "message" [--new-session] [--services] [--web] [--ask]
--model=X and --effort=Y (or EVAL_MODEL and EVAL_EFFORT) set the main agent. Defaults: sonnet, and the effort of the harness.
--allow=RULE adds one permission rule, for example --allow="Write(.claude/skills/**)". Claude Code protects .claude/.
WORK_DIR gets RUN/ (a repository of the lending fixture), RUN-N.jsonl (one stream for each turn) and RUN.json (the totals).
The flags turn off the user plugins for this session only, and the sandbox keeps writes in the repository.
--services lets the sandbox reach the package registries, Docker and localhost, for an app with a database in Docker.
--web lets the sandbox reach skills.sh, and allows WebFetch, for spec-steering: it reads the official docs.
--ask turns on AskUserQuestion. `claude -p` removes the tool, so the turn uses the control protocol of the Agent SDK:
  stream-json on stdin and --permission-prompt-tool stdio. The script answers each question with its "(Recommended)"
  option, else the first option, and writes an "eval_answer" line into the stream. It denies each other tool request.
  play(answers={regex: text}) gives a free-text answer to each question whose header or text matches the regex.
  play(answers=function) asks the function for the answers: run.py gives it the LLM user.
  play(until=function) ends the turn at the first question after the function is true, for example at an open gate.
run.py imports play() to run the evals of cases/<skill>.json.
Keep WORK_DIR outside this plugin: Claude Code reads each CLAUDE.md above the working folder.
"""

import json
import os
import re
import subprocess
import sys
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from collect import refused

REPO = Path(__file__).resolve().parents[1]
PLUGIN = Path(
    os.environ.get("EVAL_PLUGIN_DIR") or REPO
).resolve()  # EVAL_PLUGIN_DIR: run another copy of the plugin, for an A/B test
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SETTINGS = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False}}
HOME = Path.home()
WEB = ["skills.sh"]
SERVICES = {  # for this eval session only
    "network": {
        "allowedDomains": [
            "registry.npmjs.org",
            "pypi.org",
            "files.pythonhosted.org",
            "registry-1.docker.io",
            "*.docker.io",
        ],
        "allowLocalBinding": True,  # the tests reach Postgres on localhost
        "allowUnixSockets": [str(HOME / ".docker/run/docker.sock"), "/var/run/docker.sock"],
    },  # spec.py runs docker compose
    "filesystem": {
        "allowWrite": [str(HOME / ".npm"), str(HOME / ".cache"), str(HOME / "Library/Caches"), str(HOME / ".docker")]
    },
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


# claude -p stops a background subagent 10 minutes after the last reply. One spec-implementer can work for more than an hour.
ENV = {**os.environ, "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": str(2 * 60 * 60 * 1000)}
BG_STOPPED = "Background tasks still running"


def make_repo(repo: Path, fixture: str = "lending") -> None:
    """Make RUN/: an empty Git repository, or a fixture of make_repo.py (lending)."""
    if fixture == "empty":
        repo.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    else:
        subprocess.run(
            [sys.executable, str(FIXTURES / "make_repo.py"), str(repo), fixture], check=True, stdout=subprocess.DEVNULL
        )


Script = dict[str, str] | Callable[[list, str], dict[str, str]]


def answer(questions: list, script: dict[str, str] | None = None) -> dict:
    """The answers of the simulated user. SCRIPT maps a regex to a free-text answer: the first regex that matches the
    header or the question gives the answer. Else the answer is the "(Recommended)" option, else the first option."""
    out = {}
    for q in questions:
        labels = [o.get("label", "") for o in q.get("options") or []]
        text = f"{q.get('header', '')}\n{q.get('question', '')}"
        out[q.get("question", "")] = next(
            (a for k, a in (script or {}).items() if re.search(k, text, re.IGNORECASE)),
            next((l for l in labels if "(Recommended)" in l), labels[0] if labels else ""),
        )
    return out


def converse(
    command: list[str],
    message: str,
    repo: Path,
    f,
    timeout: float | None,
    script: Script | None = None,
    until: Callable[[], bool] | None = None,
) -> int:
    """One turn over the control protocol. Return the number of denied tool requests."""
    p = subprocess.Popen(
        command, cwd=repo, env=ENV, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    assert p.stdin and p.stdout  # both are PIPE
    timer = threading.Timer(timeout, p.kill) if timeout else None
    if timer:
        timer.start()

    def send(o: dict) -> None:
        assert p.stdin
        p.stdin.write(json.dumps(o) + "\n")
        p.stdin.flush()

    denied, said, grace = 0, [], None
    working = False  # a subagent runs in the background. The main agent continues when it reports
    try:
        send({"type": "control_request", "request_id": "init", "request": {"subtype": "initialize", "hooks": None}})
        send(
            {
                "type": "user",
                "message": {"role": "user", "content": message},
                "parent_tool_use_id": None,
                "session_id": "default",
            }
        )
        for line in p.stdout:
            try:
                d = json.loads(line)
            except ValueError:
                f.write(line)
                continue
            if d.get("type") != "control_response":  # the reply to initialize holds the account email: never log it
                f.write(line)
            if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
                said += [b["text"] for b in d["message"]["content"] if b["type"] == "text"]
            if d.get("type") == "control_request" and d.get("request", {}).get("subtype") == "can_use_tool":
                r, inp = d["request"], dict(d["request"].get("input") or {})
                if r.get("tool_name") == "AskUserQuestion" and until and until():
                    f.write(json.dumps({"type": "eval_stop"}) + "\n")
                    res = {"behavior": "deny", "message": "The user ends the session here.", "interrupt": True}
                    grace = threading.Timer(60, p.kill)  # for a harness that does not stop
                    grace.start()
                elif r.get("tool_name") == "AskUserQuestion":
                    asked = inp.get("questions") or []
                    inp["answers"] = script(asked, "\n\n".join(said)) if callable(script) else answer(asked, script)
                    said = []
                    f.write(json.dumps({"type": "eval_answer", "answers": inp["answers"]}, ensure_ascii=False) + "\n")
                    res = {"behavior": "allow", "updatedInput": inp}
                else:
                    denied += 1
                    res = {"behavior": "deny", "message": f"The eval does not allow {r.get('tool_name')}."}
                send(
                    {
                        "type": "control_response",
                        "response": {"subtype": "success", "request_id": d["request_id"], "response": res},
                    }
                )
            if d.get("subtype") == "background_tasks_changed":
                working = any(t.get("task_type") == "local_agent" for t in d.get("tasks") or [])
            # A resumed session first reports that its old subagent stopped. That result has no turn, and no answer to MESSAGE
            notice = d.get("num_turns") == 0 and (d.get("origin") or {}).get("kind") == "task-notification"
            if d.get("type") == "result" and not working and not notice:
                p.stdin.close()
                break
        p.wait(timeout=60)
    finally:
        for t in (timer, grace):
            if t:
                t.cancel()
        if p.poll() is None:
            p.kill()
        p.stdout.close()
    if p.returncode and p.returncode < 0 and timeout and not grace:
        raise subprocess.TimeoutExpired(command, timeout)
    return denied


def play(
    work: Path,
    run: str,
    message: str,
    *,
    new_session: bool = False,
    services: bool = False,
    web: bool = False,
    model: str | None = None,
    effort: str | None = None,
    allow: Sequence[str] = (),
    fixture: str = "lending",
    timeout: float | None = None,
    ask: bool = False,
    answers: Script | None = None,
    until: Callable[[], bool] | None = None,
    plugin: Path = PLUGIN,
) -> dict:
    """Send one user message. Return the turn record that RUN.json keeps. After TIMEOUT seconds, raise subprocess.TimeoutExpired."""
    work.mkdir(parents=True, exist_ok=True)
    repo, meta = work / run, work / f"{run}.json"
    if not repo.is_dir():
        make_repo(repo, fixture)
    m = json.loads(meta.read_text()) if meta.exists() else {"turns": []}
    session = None if new_session or not m["turns"] else m["turns"][-1]["session"]
    command = [
        "claude",
        *([] if ask else ["-p"]),
        "--model",
        model or os.environ.get("EVAL_MODEL", "sonnet"),
        "--plugin-dir",
        str(plugin),
        "--setting-sources",
        "project",
        "--strict-mcp-config",
        "--output-format",
        "stream-json",
        "--verbose",
        "--permission-mode",
        "acceptEdits",
        "--settings",
        json.dumps(settings(services, web)),
        "--allowedTools",
        ",".join(
            [
                "Bash",
                "Read",
                "Write",
                "Edit",
                "Glob",
                "Grep",
                "Agent",
                "Task",
                "Skill",
                *(["WebFetch"] if web else []),
                *allow,
            ]
        ),
    ]
    effort = effort or os.environ.get("EVAL_EFFORT")
    if effort:
        command += ["--effort", effort]
    command += ["--resume", session] if session else []
    if ask:
        command += ["--input-format", "stream-json", "--permission-prompt-tool", "stdio"]
    log, denied = work / f"{run}-{len(m['turns']) + 1}.jsonl", 0
    with open(log, "w") as f:
        if ask:
            denied = converse(command, message, repo, f, timeout, answers, until)
        else:
            subprocess.run(
                command + ["--", message],
                cwd=repo,
                env=ENV,
                stdin=subprocess.DEVNULL,
                stdout=f,
                stderr=subprocess.STDOUT,
                timeout=timeout,
                check=False,
            )
    turn: dict[str, Any] = {
        "message": message,
        "session": session,
        "peak_context": 0,
        "subagents": [],
        "cost_usd_session": 0,
        "denied": 0,
        "reply": "",
        "error": None,
        "model": None,
        "models": {},
        "questions": 0,
    }
    stopped = '{"type": "eval_stop"}' in log.read_text().splitlines()
    for line in log.read_text().splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        turn["session"] = d.get("session_id") or turn["session"]
        if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
            turn["peak_context"] = max(turn["peak_context"], context(d))
            if d["message"].get("model"):
                turn["models"][d["message"]["model"]] = turn["models"].get(d["message"]["model"], 0) + 1
                turn["model"] = max(
                    turn["models"], key=lambda k: turn["models"][k]
                )  # the main model; the harness also calls a small one
            turn["subagents"] += [
                b["input"].get("subagent_type")
                for b in d["message"]["content"]
                if b["type"] == "tool_use" and b["name"] in ("Agent", "Task")
            ]
        if d.get("type") == "eval_answer":
            turn["questions"] += len(d.get("answers") or {})
        if d.get("type") == "result":
            turn.update(reply=d.get("result", ""), cost_usd_session=round(d.get("total_cost_usd", 0), 2))
            turn["denied"] += refused(d) or denied
            denied = 0  # a turn that waits for a subagent has two results
            if d.get("is_error") and not stopped:
                turn["error"] = (d.get("subtype") or "error") + ": " + str(d.get("result", ""))[:200]
    if not stopped and not any('"type":"result"' in l or '"type": "result"' in l for l in log.read_text().splitlines()):
        turn["error"] = "no result event: " + log.read_text(errors="replace")[-200:]
    if any(l.startswith(BG_STOPPED) for l in log.read_text(errors="replace").splitlines()):
        turn["error"] = "claude stopped a background subagent before it was done"
    m["turns"].append(turn)
    meta.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    print(
        f"== {run} turn {len(m['turns'])} context={turn['peak_context']} cost={turn['cost_usd_session']} agents={turn['subagents']} denied={turn['denied']} questions={turn['questions']}",
        flush=True,
    )
    return turn


def main() -> int:
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith(("--model=", "--effort=")))
    allow = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--allow=")]
    args = [
        a
        for a in sys.argv[1:]
        if a not in ("--new-session", "--services", "--web", "--ask")
        and not a.startswith(("--model=", "--effort=", "--allow="))
    ]
    if len(args) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    turn = play(
        Path(args[0]).resolve(),
        args[1],
        args[2],
        new_session="--new-session" in sys.argv,
        services="--services" in sys.argv,
        web="--web" in sys.argv,
        ask="--ask" in sys.argv,
        model=opts.get("model"),
        effort=opts.get("effort"),
        allow=allow,
    )
    print(turn["reply"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

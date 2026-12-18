#!/usr/bin/env python3
"""Run the evals of evals.json in Claude Code, one claude -p call for each user turn.

Usage: python3 -B evals/run.py <iteration-dir> [--eval 3,4] [--model sonnet] [--effort high] [--work DIR]

Each stage starts a new session with its prompt. Each later turn sends the simulated-user script, until the stop rule holds,
the reply asks nothing, or max_turns is reached. A stage can give setup commands, which run in the repository before its prompt.
{head} in a prompt is the short id of HEAD.

The fixture of an eval is "lending" (the fixture with its history), "fresh" (manifests only), "shop" (the shop-core app
at the end of eval 6), "empty" (git init only), or {"from": ID}: a copy of the repository at the end of eval ID in the
same work folder. run.py runs eval ID first if its repository is not there. fixtures/make_repo.py makes the first three.
"web": true lets the sandbox reach skills.sh and allows WebFetch, for an eval of spec-steering.
"ask": true turns on AskUserQuestion. The script answers each question with its recommended option (run_turn.py --ask).
"answers" maps a regex to a free-text answer, for a question whose header or text matches it, for example the folder.

The repositories stay in the work folder (default: <temp>/spec-evals/<iteration name>). It must be outside this plugin,
because Claude Code reads each CLAUDE.md above the working folder. Each run writes
<iteration>/eval-<id>-<name>/claude-code/run-1/ with outputs/ and timing.json, and eval_metadata.json in the eval folder.
Then run grade.py and benchmark.py.

Only Claude Code has a runner. The codex, copilot and devin runs of iteration-0 were played by hand.
A real session costs credits: select the evals with --eval.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from collect import collect
from run_turn import PLUGIN, make_repo, play

EV = Path(__file__).resolve().parent
REPLY = ("(Simulated user.) Reply to your last question with this script. "
         "Answer only what you asked. If you asked nothing, continue the work. Script: {script}")


def state(repo: Path) -> dict | None:
    """The state.json of the first spec, or None. A done run deletes .flow/."""
    found = sorted(repo.glob(".specs/*/.flow/state.json")) + sorted(repo.glob(".specs/*/state.json"))
    try:
        return json.loads(found[0].read_text()) if found else None
    except json.JSONDecodeError:
        return None


def waiting(text: str) -> bool:
    tail = text[-1500:]
    return bool(re.search(r"\?|`(CONTINUE|CHOOSE|GATE|BLOCKED)\b|\b(reply|choose|pick|select|answer|approve|options?|confirm|which|decide|tell me|let me know|waiting for)\b", tail, re.IGNORECASE))


def stopped(stop: dict, repo: Path, reply: str) -> bool:
    st = state(repo)
    if stop.get("state") and st and all(st.get(k) == v for k, v in stop["state"].items()):
        return True
    if stop.get("done") and list(repo.glob(".specs/*/tasks.md")) and (st is None or st.get("status") == "done"):
        return True
    if stop.get("file") and (repo / stop["file"]).exists() and not waiting(reply):
        return True
    return not waiting(reply)


def build(ev: dict, evals: dict, work: Path, iteration: Path, opts) -> Path:
    repo = work / name(ev)
    if repo.exists():
        shutil.rmtree(repo)
        for f in work.glob(f"{name(ev)}-*.jsonl"):
            f.unlink()
        (work / f"{name(ev)}.json").unlink(missing_ok=True)
    fx = ev["fixture"]
    if isinstance(fx, dict):
        base = evals[fx["from"]]
        if not (work / name(base)).is_dir():
            run_one(base, evals, work, iteration, opts)
        shutil.copytree(work / name(base), repo, symlinks=True)
    else:
        make_repo(repo, fx)
    return repo


def name(ev: dict) -> str:
    return f"eval-{ev['id']}-{ev['name']}"


def run_one(ev: dict, evals: dict, work: Path, iteration: Path, opts) -> None:
    repo = build(ev, evals, work, iteration, opts)
    run_dir = iteration / name(ev) / "claude-code" / "run-1"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)
    (iteration / name(ev) / "eval_metadata.json").write_text(json.dumps(ev, indent=1, ensure_ascii=False) + "\n")
    kw: dict[str, Any] = {"services": ev.get("services", False), "web": ev.get("web", False), "model": opts.model or ev.get("model"), "effort": opts.effort or ev.get("effort"),
          "allow": ev.get("allow", []), "ask": ev.get("ask", False), "answers": ev.get("answers")}
    ran, n = [], 0
    for stage in ev["stages"]:
        for cmd in stage.get("setup", []):
            subprocess.run(cmd, shell=True, cwd=repo, check=True)
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=repo, capture_output=True, text=True, check=False).stdout.strip()
        prompt, first = stage["prompt"].replace("{head}", head), n
        reply = play(work, name(ev), prompt, new_session=True, **kw)["reply"]
        n += 1
        while not stopped(stage["stop"], repo, reply) and n - first < stage["stop"].get("max_turns", 10):
            reply = play(work, name(ev), REPLY.format(script=stage["simulated_user"]), **kw)["reply"]
            n += 1
        ran.append({"prompt": prompt[:200], "first_turn": first + 1, "turns": n - first})
    collect(work, name(ev), run_dir, stages=ran)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("iteration")
    ap.add_argument("--eval", default="", help="comma-separated ids; default: every Claude Code eval")
    ap.add_argument("--model", help="the main agent model; default: the model of the eval")
    ap.add_argument("--effort", help="the main agent effort; default: the effort of the eval")
    ap.add_argument("--work", help="the folder of the repositories, outside this plugin")
    a = ap.parse_args()
    iteration = Path(a.iteration).resolve()
    work = Path(a.work).resolve() if a.work else Path(tempfile.gettempdir()) / "spec-evals" / iteration.name
    if work.is_relative_to(PLUGIN):
        sys.exit(f"{work} is inside the plugin. Give a --work folder outside it.")
    evals = {e["id"]: e for e in json.loads((EV / "evals.json").read_text())["evals"]}
    ids = [int(i) for i in a.eval.split(",") if i] or [i for i, e in evals.items() if "claude-code" in e["harnesses"]]
    for i in ids:
        if "claude-code" not in evals[i]["harnesses"]:
            print(f"skip eval {i}: no runner for {', '.join(evals[i]['harnesses'])}", file=sys.stderr)
            continue
        run_one(evals[i], evals, work, iteration, a)
    return 0


if __name__ == "__main__":
    sys.exit(main())

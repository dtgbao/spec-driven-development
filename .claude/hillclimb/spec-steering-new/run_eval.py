#!/usr/bin/env python3
"""Run /spec-steering new on each case of cases.json, grade it, and write the hillclimb files.

Usage: run_eval.py --variant baseline|v<N> [--model sonnet] [--effort high] [--reps 1] [--cases ID,ID]
                   [--concurrency 4] [--timeout-s 1800] [--regrade] [--approve-harness]

Each (case, rep) builds its fixture repository in a temporary folder, runs `claude -p` with this plugin
(evals/run_turn.play), answers with the simulated user until coding-standards-draft/SKILL.md exists or
max_turns, then copies the outputs (evals/collect.py) and grades them (grade_case.py).

Writes, under <variant>/: results.jsonl (one row for each scored attempt), errors.jsonl (failed attempts,
never scored), traces/<id>_rep<k>.json (the transcript as Turn[]) and out/<id>_rep<k>/ (the outputs).
A (case, rep) that has a row is not run again. --regrade grades out/ again and writes results.jsonl new.

Harness gate: the sha256 of this file, grade_case.py, cases.json and each path of _state.json harness_paths
must equal _state.json harness_sha. Else the runner stops with exit 2. Only a person passes --approve-harness.
"""
import argparse
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FLOW = Path(__file__).resolve().parent
ROOT = FLOW.parents[2]
sys.path.insert(0, str(ROOT / "evals"))
sys.path.insert(0, str(FLOW))
from collect import collect  # noqa: E402
from run import REPLY, stopped  # noqa: E402
from run_turn import play  # noqa: E402

import grade_case as grader  # noqa: E402

SPEC = json.loads((FLOW / "cases.json").read_text())
TRANSIENT = re.compile(r"rate.?limit|overloaded|\b(429|500|502|503|529)\b|timed? ?out|ECONNRESET", re.I)
LOCK = threading.Lock()


class Failed(Exception):
    def __init__(self, failure_class: str, message: str, usage: dict | None = None):
        super().__init__(message)
        self.failure_class, self.usage = failure_class, usage or {}


def eprint(*a) -> None:
    print(*a, file=sys.stderr, flush=True)


def harness_sha(state: dict) -> tuple[str, list[str]]:
    paths = [FLOW / "run_eval.py", FLOW / "grade_case.py", FLOW / "cases.json", *(ROOT / p for p in state.get("harness_paths", []))]
    files = sorted({f for p in paths for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts))})
    h = hashlib.sha256()
    for f in files:
        h.update(f.relative_to(ROOT).as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest(), [f.relative_to(ROOT).as_posix() for f in files]


def check_harness(approve: bool) -> dict:
    path = FLOW / "_state.json"
    state = json.loads(path.read_text()) if path.exists() else {}
    sha, files = harness_sha(state)
    if state.get("harness_sha") == sha:
        return state
    if approve:
        state["harness_sha"] = sha
        path.write_text(json.dumps(state, indent=1) + "\n")
        eprint(f"harness approved: sha256 {sha[:12]} over {len(files)} files, recorded in {path.name}")
        return state
    was = state.get("harness_sha")
    eprint(f"{'no approved harness sha' if not was else f'harness changed: approved {was[:12]}, now {sha[:12]}'} over {len(files)} files.")
    eprint("Review the harness, then run once with --approve-harness. That approval is a person's, never the agent's.")
    sys.exit(2)


def usage_of(out: Path) -> dict:
    u = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    for log in sorted((out / "outputs/turns").glob("*.jsonl")):
        for line in open(log):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("type") == "result":
                for k in u:
                    u[k] += (d.get("usage") or {}).get(k, 0)
    return u


def trace(out: Path, prompts: list[str]) -> list[dict]:
    """The transcript as Turn[]: user, assistant, tool_call and tool_result turns of the main agent."""
    turns = []
    for log, prompt in zip(sorted((out / "outputs/turns").glob("*.jsonl")), prompts):
        turns.append({"role": "user", "content": prompt})
        for line in open(log):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("parent_tool_use_id"):
                continue
            for b in (d.get("message") or {}).get("content") or [] if d.get("type") in ("assistant", "user") else []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and d["type"] == "assistant" and b["text"].strip():
                    turns.append({"role": "assistant", "content": b["text"]})
                elif b.get("type") == "tool_use":
                    turns.append({"role": "tool_call", "name": b["name"], "content": json.dumps(b.get("input"), indent=1)[:4000]})
                elif b.get("type") == "tool_result":
                    c = b.get("content")
                    text = c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c or [] if isinstance(x, dict))
                    turns.append({"role": "tool_result", "content": text[:4000]})
    skill = out / "outputs/coding-standards"
    files = [skill / "SKILL.md", *sorted((skill / "references").glob("*.md"))] if (skill / "SKILL.md").is_file() else []
    if files:
        turns.append({"role": "assistant", "content": "Files of coding-standards-draft/:",
                      "attachments": [{"kind": "text", "ref": f.relative_to(FLOW).as_posix(), "alt": f.name} for f in files]})
    return turns


def attempt(case: dict, rep: int, a, vdir: Path) -> dict:
    work = Path(tempfile.gettempdir()) / "spec-steering-hc" / a.variant / f"{case['id']}_rep{rep}"
    shutil.rmtree(work, ignore_errors=True)
    run, deadline, t0 = case["id"], time.time() + a.timeout_s, time.time()
    kw = {"web": True, "model": a.model, "effort": a.effort, "fixture": case["fixture"]}
    message, turns = SPEC["prompt"], []
    try:
        for n in range(SPEC["max_turns"]):
            turn = play(work, run, message, new_session=n == 0, timeout=max(1.0, deadline - time.time()), **kw)
            turns.append(turn)
            if turn["error"]:
                raise Failed("transient" if TRANSIENT.search(turn["error"]) else "app_error", turn["error"])
            if stopped({"file": SPEC["stop_file"]}, work / run, turn["reply"]):
                break
            message = REPLY.format(script=SPEC["script"])
    except subprocess.TimeoutExpired:
        raise Failed("timeout", f"no stop after {a.timeout_s} s, {len(turns)} turns")
    latency = round(time.time() - t0, 1)
    out = vdir / "out" / f"{case['id']}_rep{rep}"
    collect(work, run, out)
    summary = json.loads((out / "outputs/summary.json").read_text())
    counts = {}
    for t in turns:
        for m, n in (t.get("models") or {}).items():
            counts[m] = counts.get(m, 0) + n
    model = max(counts, key=counts.get) if counts else None
    if a.model and a.model.startswith("claude-") and model and not model.startswith(a.model):
        raise Failed("serving_substitution", f"served {model}, requested {a.model}")
    u = usage_of(out)
    if not model or not summary.get("cost_usd") or not u["output_tokens"]:  # a zero here is a runner bug, not a result
        raise Failed("missing_field", f"model={model} cost={summary.get('cost_usd')} usage={u}")
    g = grader.grade(case, out)
    (vdir / "traces").mkdir(exist_ok=True)
    (vdir / "traces" / f"{case['id']}_rep{rep}.json").write_text(json.dumps(trace(out, [t["message"] for t in turns]), indent=1))
    shutil.rmtree(work, ignore_errors=True)
    return {"prompt_id": case["id"], "rep": rep, "prompt": f"{SPEC['prompt']} on fixture {case['fixture']}", "tags": case["tags"],
            "meta": {"fixture": case["fixture"], **({"twin_of": case["twin_of"]} if case.get("twin_of") else {})},
            "model": model, "usage": u, "status": "ok", "latency_s": latency, "cost_usd": summary["cost_usd"],
            "turns": len(turns), "in_tokens": u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"],
            "out_tokens": u["output_tokens"], **g}


def append(path: Path, row: dict) -> None:
    with LOCK, open(path, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def worker(case: dict, rep: int, a, vdir: Path) -> bool:
    for n in range(3):
        try:
            row = attempt(case, rep, a, vdir)
            append(vdir / "results.jsonl", row)
            eprint(f"[{a.variant}] {case['id']} rep{rep}: facts={row['grade']['facts']} cost={row['cost_usd']} turns={row['turns']}")
            return True
        except Failed as e:
            if e.failure_class == "transient" and n < 2:
                wait = 30 * 2 ** n * (1 + random.random())
                eprint(f"[{a.variant}] {case['id']} rep{rep}: {e} - retry in {wait:.0f} s")
                time.sleep(wait)
                continue
            append(vdir / "errors.jsonl", {"prompt_id": case["id"], "rep": rep, "failure_class": e.failure_class, "error": str(e)[:400]})
            eprint(f"[{a.variant}] {case['id']} rep{rep}: FAILED {e.failure_class}: {str(e)[:200]}")
            return False
        except Exception as e:  # a runner bug: record it, never score it
            append(vdir / "errors.jsonl", {"prompt_id": case["id"], "rep": rep, "failure_class": "runner", "error": repr(e)[:400]})
            eprint(f"[{a.variant}] {case['id']} rep{rep}: RUNNER ERROR {e!r}")
            return False
    return False


def regrade(cases: dict, vdir: Path) -> None:
    path = vdir / "results.jsonl"
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []
    for r in rows:
        out = vdir / "out" / f"{r['prompt_id']}_rep{r['rep']}"
        r.update(grader.grade(cases[r["prompt_id"]], out))
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    eprint(f"regraded {len(rows)} rows in {path.relative_to(ROOT)}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--variant", required=True)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--cases", default="", help="comma-separated ids; default: all")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--timeout-s", type=float, default=1800)
    ap.add_argument("--regrade", action="store_true")
    ap.add_argument("--approve-harness", action="store_true")
    a = ap.parse_args()
    if not re.fullmatch(r"baseline|v\d+", a.variant) or a.reps < 1 or a.concurrency < 1:
        ap.error("--variant is baseline or v<N>; --reps and --concurrency are 1 or more")
    check_harness(a.approve_harness)
    cases = {c["id"]: c for c in SPEC["cases"]}
    want = [x for x in a.cases.split(",") if x] or list(cases)
    if unknown := [x for x in want if x not in cases]:
        ap.error(f"unknown cases: {unknown}")
    vdir = FLOW / a.variant
    if a.regrade:
        regrade(cases, vdir)
        return 0
    (vdir / "traces").mkdir(parents=True, exist_ok=True)
    path = vdir / "results.jsonl"
    done = {(r["prompt_id"], r["rep"]) for r in (json.loads(l) for l in path.read_text().splitlines() if l.strip())} if path.exists() else set()
    tasks = [(cases[i], k) for i in want for k in range(a.reps) if (i, k) not in done]
    eprint(f"[{a.variant}] {len(tasks)} of {len(want) * a.reps} (case, rep) to run, model={a.model} effort={a.effort}")
    with ThreadPoolExecutor(a.concurrency) as pool:
        ok = sum(pool.map(lambda t: worker(*t, a, vdir), tasks))
    eprint(f"[{a.variant}] {ok} scored, {len(tasks) - ok} failed")
    return 0 if ok == len(tasks) else 1


if __name__ == "__main__":
    sys.exit(main())

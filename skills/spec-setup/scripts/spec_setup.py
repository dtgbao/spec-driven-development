#!/usr/bin/env python3
"""Write the subagents of the spec skill in the format of a harness, with a model and an effort for each.

  spec_setup.py models HARNESS
  spec_setup.py write HARNESS --scope project|user --set AGENT=MODEL[:EFFORT] ... [--dry-run] [--overwrite PATH]
  spec_setup.py show HARNESS --scope project|user
  spec_setup.py remove HARNESS --scope project|user

Each file has a marker with a hash. Setup changes or deletes a file only if the marker agrees with the content.
"""

from __future__ import annotations

import argparse
import contextlib
import difflib
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[3] / "agents"
MARKER = "spec-setup sha256="
CLAUDE_EFFORTS = ["low", "medium", "high", "xhigh", "max"]


class Stop(Exception):
    pass


def run(*command: str) -> str:
    try:
        r = subprocess.run(command, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Stop(f"cannot read the models: {' '.join(command)}: {e}")
    if r.returncode:
        raise Stop(f"cannot read the models: {' '.join(command)}: exit {r.returncode} {r.stderr.strip()[:200]}")
    return r.stdout


# --- models: name -> efforts. An empty list means that the model has no effort setting.


def claude_models() -> dict[str, list[str]]:
    m = re.search(r"--effort <level>.*?\(([^)]*)\)", run("claude", "--help"), re.DOTALL)
    efforts = re.findall(r"[a-z]+", m.group(1)) if m else CLAUDE_EFFORTS
    return {name: efforts for name in ("fable", "opus", "sonnet", "haiku", "inherit")}


def codex_models() -> dict[str, list[str]]:
    data = json.loads(run("codex", "debug", "models"))
    return {
        m["slug"]: [x["effort"] for x in m.get("supported_reasoning_levels", [])]
        for m in data["models"]
        if m.get("visibility") == "list"
    }


def copilot_models() -> dict[str, list[str]]:
    part = re.search(r"`model`:.*?\n((?:\s+- \"[^\"]+\"\n)+)", run("copilot", "help", "config"))
    m = re.search(r"--reasoning-effort <level>.*?possible values: ([^\]]*)\]", run("copilot", "--help"), re.DOTALL)
    efforts = re.findall(r"[a-z]+", m.group(1)) if m else []
    return {name: efforts for name in re.findall(r'"([^"]+)"', part.group(1) if part else "")}


def devin_models() -> dict[str, list[str]]:
    """The effort is a suffix of the model ID, so group the IDs that differ only in the suffix."""
    ids = re.findall(r"^  ([a-z0-9][a-z0-9.-]*)  ", run("devin", "models", "list"), re.MULTILINE)
    out: dict[str, list[str]] = {}
    for i in ids:
        m = re.fullmatch(r"(.+)-(none|minimal|low|medium|high|xhigh|max)", i)
        out.setdefault(m.group(1) if m else i, [])
        if m:
            out[m.group(1)].append(m.group(2))
    return out


MODELS = {"claude": claude_models, "codex": codex_models, "copilot": copilot_models, "devin": devin_models}


# --- files


def folder(harness: str, scope: str) -> Path:
    home = Path.home()
    if harness == "codex":
        if scope == "project":
            raise Stop("Codex reads subagents reliably only from the user folder. Use --scope user.")
        return Path(os.environ.get("CODEX_HOME") or home / ".codex") / "agents"
    project = {"claude": ".claude/agents", "copilot": ".github/agents", "devin": ".devin/agents"}
    user = {
        "claude": Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude") / "agents",
        "copilot": Path(os.environ.get("COPILOT_HOME") or home / ".copilot") / "agents",
        "devin": Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config") / "devin/agents",
    }
    if scope == "user":
        return user[harness]
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    return (Path(r.stdout.strip()) if r.returncode == 0 else Path.cwd()) / project[harness]


def agents() -> dict[str, dict]:
    out = {}
    for p in sorted(SOURCE.glob("spec-*.md")):
        _, head, body = p.read_text(encoding="utf-8").split("---\n", 2)
        meta = dict(re.findall(r"^([\w-]+):\s*(.*)$", head, re.MULTILINE))
        out[meta["name"]] = {**meta, "body": body.strip() + "\n"}
    return out


def sign(text: str) -> str:
    """Replace the line "#@" with the marker. The hash covers all the other lines."""
    return text.replace("#@\n", f"# {MARKER}{hashlib.sha256(text.encode()).hexdigest()}\n", 1)


def is_ours(text: str) -> bool:
    m = re.search(rf"^# {MARKER}([0-9a-f]{{64}})\n", text, re.MULTILINE)
    return bool(m) and hashlib.sha256(text.replace(m.group(0), "#@\n", 1).encode()).hexdigest() == m.group(1)


def render(harness: str, agent: dict, model: str, effort: str | None) -> str:
    q = json.dumps  # a JSON string is a correct YAML and TOML string
    if harness == "codex":
        lines = ["#@", f"name = {q(agent['name'])}", f"description = {q(agent['description'])}", f"model = {q(model)}"]
        if effort:
            lines.append(f"model_reasoning_effort = {q(effort)}")
        lines += ['sandbox_mode = "workspace-write"', f"developer_instructions = '''\n{agent['body']}'''"]
        return sign("\n".join(lines) + "\n")
    head = ["---", "#@", f"name: {agent['name']}", f"description: {q(agent['description'])}"]
    if harness == "devin":
        head.append(f"model: {model}" + (f"-{effort}" if effort else ""))
    else:
        head.append(f"model: {model}")
        if effort:
            head.append(f"{'effort' if harness == 'claude' else 'reasoning-effort'}: {effort}")
    if harness == "claude":
        head += [f"{key}: {agent[key]}" for key in ("tools", "disallowedTools") if key in agent]
    return sign("\n".join(head + ["---", ""]) + "\n" + agent["body"])


def file_name(harness: str, agent: str) -> str:
    return agent + {"codex": ".toml", "copilot": ".agent.md"}.get(harness, ".md")


# --- commands


def choices(items: list[str], names: list[str]) -> dict[str, tuple[str, str | None]]:
    out: dict[str, tuple[str, str | None]] = {}
    for item in sorted(items, key=lambda i: not i.startswith("all=")):
        m = re.fullmatch(r"([\w-]+)=([^:\s]+)(?::(\w+))?", item)
        if not m or m.group(1) not in names + ["all"]:
            raise Stop(f'"{item}" is not correct. Use AGENT=MODEL:EFFORT. Agents: {", ".join(names)}, all.')
        for n in names if m.group(1) == "all" else [m.group(1)]:
            out[n] = (m.group(2), m.group(3))
    absent = [n for n in names if n not in out]
    if absent:
        raise Stop(f"no model for: {', '.join(absent)}. Ask the user, or use --set all=MODEL:EFFORT.")
    return out


def check(harness: str, picked: dict[str, tuple[str, str | None]]) -> None:
    known = MODELS[harness]()
    for agent, (model, effort) in picked.items():
        full_claude_id = harness == "claude" and model.startswith("claude-")
        if model not in known and not full_claude_id:
            near = difflib.get_close_matches(model, known, 3, 0.4)
            raise Stop(
                f'{agent}: {harness} has no model "{model}". Near names: {", ".join(near) or "none"}. Run: spec_setup.py models {harness}'
            )
        efforts = known.get(model, CLAUDE_EFFORTS)
        if effort and effort not in efforts:
            raise Stop(f'{agent}: "{model}" has no effort "{effort}". It has: {", ".join(efforts) or "none"}.')
        if harness == "devin" and not effort and model not in re.findall(r"\S+", run("devin", "models", "list")):
            raise Stop(f'{agent}: "{model}" needs an effort: {", ".join(efforts)}.')


def cmd_models(a) -> None:
    for name, efforts in MODELS[a.harness]().items():
        print(f"{name}: {', '.join(efforts) or 'no effort setting'}")


def cmd_write(a) -> None:
    source = agents()
    picked = choices(a.set, list(source))
    check(a.harness, picked)
    target = folder(a.harness, a.scope)
    allowed = {Path(p).expanduser().resolve() for p in a.overwrite}
    plan, conflicts = [], []
    for name, agent in source.items():
        path = target / file_name(a.harness, name)
        new = render(a.harness, agent, *picked[name])
        old = path.read_text(encoding="utf-8") if path.is_file() else None
        if old is not None and old != new and not is_ours(old) and path.resolve() not in allowed:
            conflicts.append((path, old, new))
        plan.append((path, old, new))
    if conflicts:
        for path, old, new in conflicts:
            print(f"CONFLICT {path}: setup did not write this version.")
            print(
                "".join(list(difflib.unified_diff(old.splitlines(True), new.splitlines(True), "now", "new", n=0))[:30])
            )
        raise Stop("Nothing was written. Ask the user about each file. Then use --overwrite PATH.")
    for path, old, new in plan:
        word = "SAME" if old == new else "CHANGE" if old is not None else "CREATE"
        print(f"{'DRY-RUN ' if a.dry_run else ''}{word} {path}")
        if a.dry_run or old == new:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if old is not None and not is_ours(old):
            path.with_name(path.name + ".bak").write_text(old, encoding="utf-8")
        path.write_text(new, encoding="utf-8")


def cmd_show(a) -> None:
    for name in agents():
        path = folder(a.harness, a.scope) / file_name(a.harness, name)
        if not path.is_file():
            print(f"{name}: absent")
            continue
        text = path.read_text(encoding="utf-8")
        values = re.findall(
            r"^(?:model|effort|reasoning-effort|model_reasoning_effort)\s*[:=]\s*(.+)$", text, re.MULTILINE
        )
        print(
            f"{name}: {' '.join(v.strip(chr(34)) for v in values)}{'' if is_ours(text) else ' (not from setup, or changed)'}"
        )


def cmd_remove(a) -> None:
    for name in agents():
        path = folder(a.harness, a.scope) / file_name(a.harness, name)
        if not path.is_file():
            continue
        if is_ours(path.read_text(encoding="utf-8")):
            path.unlink()
            print(f"REMOVED {path}")
        else:
            print(f"KEPT {path}: setup did not write this version.")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="command", required=True)
    for name, fn in (("models", cmd_models), ("write", cmd_write), ("show", cmd_show), ("remove", cmd_remove)):
        c = sub.add_parser(name)
        c.add_argument("harness", choices=list(MODELS))
        if name != "models":
            c.add_argument("--scope", choices=["project", "user"], required=True)
        if name == "write":
            c.add_argument("--set", action="append", default=[], metavar="AGENT=MODEL:EFFORT")
            c.add_argument("--overwrite", action="append", default=[], metavar="PATH")
            c.add_argument("--dry-run", action="store_true")
        c.set_defaults(fn=fn)
    a = p.parse_args(argv)
    try:
        a.fn(a)
        return 0
    except Stop as e:
        print(e)
        return 1


if __name__ == "__main__":
    with contextlib.suppress(AttributeError, ValueError):  # "| head" must not cause a traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())

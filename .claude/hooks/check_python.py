#!/usr/bin/env python3
"""PostToolUse hook: format, lint and type-check each Python file that Claude changes.

ruff format writes the file. It skips a file whose committed version is not formatted,
so that a small edit does not give a large diff. ruff check and ty only report.
Exit code 2 sends the findings to Claude.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

RUFF = ["uvx", "ruff@0.17.8"]
TY = ["uvx", "ty@1.5.0"]


def changed_files(event):
    path = event.get("tool_input", {}).get("file_path")
    if path:
        return [Path(path)]
    response = event.get("tool_response")
    diff = (response.get("bashEditDiff") if isinstance(response, dict) else None) or {}
    paths = [*(diff.get("changedFiles") or []), *(diff.get("createdFiles") or [])]
    return [Path(p) for p in dict.fromkeys(paths) if isinstance(p, str)]


def is_python(path):
    if not path.is_file():
        return False
    if path.suffix in (".py", ".pyi"):
        return True
    if path.suffix:
        return False
    with path.open("rb") as file:
        return re.match(rb"#!.*\bpython", file.readline(200)) is not None


def run(args, cwd, **options):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False, **options)


def repo_root(path):
    """Return the root of the repository or worktree of the file, if it is a checkout of this plugin."""
    result = run(["git", "rev-parse", "--show-toplevel"], path.parent)
    root = Path(result.stdout.strip())
    return root if result.returncode == 0 and (root / ".claude/hooks" / Path(__file__).name).is_file() else None


def can_format(name, root):
    """A new file, or a file whose committed version is formatted."""
    old = run(["git", "show", f"HEAD:{name}"], root)
    if old.returncode != 0:
        return True
    check = [*RUFF, "format", "--no-cache", "--check", "--stdin-filename", name, "-"]
    return run(check, root, input=old.stdout).returncode == 0


def check(path):
    path = path.resolve()
    root = repo_root(path)
    if root is None:
        return []
    name = path.relative_to(root.resolve()).as_posix()
    commands = [
        [*RUFF, "check", "--no-cache", "--force-exclude", "--quiet", "--output-format", "concise", name],
        [*TY, "check", "--force-exclude", "--output-format", "concise", name],
    ]
    if can_format(name, root):
        commands.insert(0, [*RUFF, "format", "--no-cache", "--force-exclude", name])
    findings = []
    for command in commands:
        result = run(command, root)
        if result.returncode != 0:
            output = (result.stdout + result.stderr).strip()
            findings.append(f"{command[1]} {command[2]} {name}:\n{output}")
    return findings


def main():
    files = [path for path in changed_files(json.load(sys.stdin)) if is_python(path)]
    findings = [finding for path in files for finding in check(path)]
    if findings:
        print("Fix the findings that your change caused.", *findings, sep="\n\n", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

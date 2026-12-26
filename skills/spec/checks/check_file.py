"""Hook of a coding agent: format and lint each file that the agent changes, and give the findings to the agent.

checks.json in this folder has the commands. The hook puts the path of the file after each command:
  {"checks": [{"in": "web", "files": ["*.ts", "*.tsx"], "format": ["npx", "oxfmt"], "lint": ["npx", "oxlint"]}]}
"in" is the folder where the command runs. "format" must write the file, and "lint" must not change it.

- It formats only a new file, or a file that was formatted in the last commit, so that a small edit gives a small diff.
- It runs no type check, because a type check reads the full project.
- With --copilot, the findings go to standard output as JSON. Without it, they go to standard error with exit code 2.
"""

import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

PATCH = re.compile(r"^\*\*\* (?:Add|Update) File: (.+)$|^\*\*\* Move to: (.+)$", re.MULTILINE)


def run(args, cwd):
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return subprocess.CompletedProcess(args, 127, "", f"{args[0]} is not installed.")


def changed_files(event):
    """The files of an edit in Claude Code, Codex, Copilot and Devin."""
    given = event.get("tool_input") or event.get("toolArgs") or {}
    if isinstance(given, str):
        try:
            given = json.loads(given)
        except ValueError:
            given = {"command": given}
    paths = [given[k] for k in ("file_path", "filePath", "path") if isinstance(given.get(k), str)]
    for key in ("command", "input", "patch"):  # the form of apply_patch
        if isinstance(given.get(key), str):
            paths += [a or b for a, b in PATCH.findall(given[key])]
    response = event.get("tool_response")
    diff = (response.get("bashEditDiff") if isinstance(response, dict) else None) or {}
    paths += [p for k in ("changedFiles", "createdFiles") for p in diff.get(k) or [] if isinstance(p, str)]
    here = Path(event.get("cwd") or ".")
    return list(dict.fromkeys((here / p.strip()).resolve() for p in paths))


def can_format(command, path, root, folder):
    """A new file, or a file whose committed version does not change when the formatter runs."""
    old = subprocess.run(
        ["git", "show", f"HEAD:{path.relative_to(root).as_posix()}"], cwd=root, capture_output=True, check=False
    )
    if old.returncode:
        return True
    copy = path.with_name(f"{path.stem}_committed_copy{path.suffix}")  # beside the file, so that its settings apply
    if copy.exists():
        return False
    try:
        copy.write_bytes(old.stdout)
        done = run([*command, copy.relative_to(folder).as_posix()], folder)
        return done.returncode == 0 and copy.read_bytes() == old.stdout
    finally:
        copy.unlink(missing_ok=True)


def check(path, root, checks):
    findings = []
    for item in checks:
        folder = (root / item.get("in", ".")).resolve()
        if not path.is_relative_to(folder) or not any(fnmatch.fnmatch(path.name, p) for p in item["files"]):
            continue
        name = path.relative_to(folder).as_posix()
        commands = [item["lint"]] if item.get("lint") else []
        if item.get("format") and can_format(item["format"], path, root, folder):
            commands.insert(0, item["format"])
        for command in commands:
            result = run([*command, name], folder)
            if result.returncode:
                findings.append(f"{' '.join(command)} {name}:\n{(result.stdout + result.stderr).strip()[:4000]}")
    return findings


def main():
    event = json.load(sys.stdin)
    top = run(["git", "rev-parse", "--show-toplevel"], Path(__file__).resolve().parent)
    if top.returncode:
        return 0
    root = Path(top.stdout.strip()).resolve()
    checks = json.loads((Path(__file__).resolve().parent / "checks.json").read_text(encoding="utf-8"))["checks"]
    files = [p for p in changed_files(event) if p.is_file() and p.is_relative_to(root)]
    findings = [f for p in files for f in check(p, root, checks)]
    if not findings:
        return 0
    text = "\n\n".join(["Fix the findings that your change caused.", *findings])
    if "--copilot" in sys.argv:
        print(json.dumps({"additionalContext": text}))
        return 0
    print(text, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

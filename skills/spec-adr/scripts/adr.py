#!/usr/bin/env python3
"""Find the architecture decision records (ADRs) of a repository, and lint them.

  adr.py find           each ADR folder, its next number and format, and each ADR with its status
  adr.py lint FOLDER    check the ADRs that use templates/adr.md

Output of lint: file:line error RULE message. The exit code is 1 if there is an error.
"""

from __future__ import annotations

import argparse
import contextlib
import re
import signal
import subprocess
import sys
from datetime import date
from pathlib import Path

DEFAULT = "docs/adr"
FOLDERS = {"adr", "adrs", "decisions", "decision-records"}
FILE = re.compile(r"(?:adr[-_]?)?(\d{3,4})[-_].+\.(?:md|rst|adoc)", re.IGNORECASE)
NAME = re.compile(r"(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md")
TITLE = re.compile(r"# ADR-(\d{4}): \S")
SECTIONS = ("Status", "Date", "Context", "Decision", "Alternatives Considered", "Consequences", "Sources")
STATUS = re.compile(
    r"(?:Proposed|Deprecated|Accepted(?:\. Supersedes ADR-\d{4}(?:, ADR-\d{4})*)?|Superseded by ADR-\d{4})\.?"
)
PLACEHOLDER = re.compile(r"\b(TBD|TODO|FIXME|XXX)\b|\?\?\?|<[A-Za-z][^<>=\n]* [^<>=\n]*>")  # not in inline code
FIELD = re.compile(r"<(?:number|name|path|commit|Option|YYYY-MM-DD)>")  # a field of the template, also in inline code
PATH = re.compile(r"[\w.@+()\[\]-]+(/[\w.@+()\[\]-]*)+")
COMMIT = re.compile(r"[0-9a-f]{7,40}")
MAX_LINES = 80


def git(root: Path, *args: str) -> str | None:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return r.stdout if r.returncode == 0 else None


def repo_root(start: Path) -> Path:
    out = git(start, "rev-parse", "--show-toplevel")
    return Path(out.strip()) if out else start


def sections(lines: list[str]) -> list[tuple[str, int, str]]:
    """Each ## part: (title, line, body). A heading in a code fence is not a part."""
    out: list[tuple[str, int, str]] = []
    fence = ""
    for n, line in enumerate(lines, 1):
        m = re.match(r"\s*(```+|~~~+)", line)
        if m and (not fence or m.group(1).startswith(fence)):
            fence = "" if fence else m.group(1)
        if not fence and (h := re.match(r"##\s+(.+?)\s*$", line)):
            out.append((h.group(1), n, ""))
        elif out:
            title, at, body = out[-1]
            out[-1] = (title, at, body + line + "\n")
    return out


# --- find


def adr_folders(root: Path) -> dict[str, list[Path]]:
    """Each folder with ADRs, and the folder of an .adr-dir file."""
    listed = git(root, "ls-files", "-co", "--exclude-standard", "-z")
    files = (
        [root / n for n in listed.split("\0") if n]
        if listed is not None
        else [p for p in root.rglob("*") if p.is_file()]
    )
    found: dict[str, list[Path]] = {}
    config = root / ".adr-dir"
    if config.is_file() and (name := config.read_text(encoding="utf-8").strip()):
        found[Path(name).as_posix()] = []
    for p in sorted(set(files)):
        folder = p.parent.relative_to(root).as_posix()
        if FILE.fullmatch(p.name) and p.is_file() and (p.parent.name.lower() in FOLDERS or folder in found):
            found.setdefault(folder, []).append(p)
    return found


def describe(path: Path) -> tuple[str, str]:
    """(status, title) of an ADR in any form."""
    text = path.read_text(encoding="utf-8", errors="replace")
    status = re.search(
        r"^(?:#+ *Status *\n+|Status\n[-=~]+\n+|[-*\s]*\**Status:?\**:? *)([^\n]+)", text, re.IGNORECASE | re.MULTILINE
    )
    title = re.search(r"^# +(.+)$|^(.+)\n[=]{3,}$", text, re.MULTILINE)
    return status.group(1).strip() if status else "?", (
        title.group(1) or title.group(2)
    ).strip() if title else path.stem


def cmd_find(root: Path) -> int:
    found = adr_folders(root) or {DEFAULT: []}
    for folder, files in found.items():
        numbers = [m.group(1) for p in files if (m := FILE.fullmatch(p.name))]
        width = len(numbers[-1]) if numbers else 4
        ours = all(
            NAME.fullmatch(p.name) and TITLE.match(p.read_text(encoding="utf-8", errors="replace")) for p in files
        )
        print(
            f"FOLDER {folder} ADRS {len(files)} NEXT {max(map(int, numbers), default=0) + 1:0{width}d} FORMAT {'template' if ours else 'other'}"
        )
        for p in files:
            status, title = describe(p)
            print(f"  {p.name} [{status}] {title}")
    if len(found) > 1:
        print("CONFLICT more than one folder has ADRs. Ask the user which one to use.")
    return 0


# --- lint


def lint(folder: Path) -> list[str]:
    found: list[str] = []
    root = repo_root(folder)

    def add(path: Path, line: int, rule: str, message: str) -> None:
        found.append(f"{path.name}:{line} error {rule} {message}")

    files = sorted(p for p in folder.glob("*.md") if p.name.lower() not in ("readme.md", "index.md", "template.md"))
    if not files:
        return [f"{folder.name}:1 error NAME the folder has no ADR."]
    statuses: dict[str, tuple[Path, int, str]] = {}
    for p in files:
        lines = p.read_text(encoding="utf-8").splitlines()
        name, title = NAME.fullmatch(p.name), TITLE.match(lines[0] if lines else "")
        if not name:
            add(p, 1, "NAME", 'the file name must be "<4 digits>-<lowercase words>.md".')
        elif not title or title.group(1) != name.group(1):
            add(p, 1, "NAME", f'the first line must be "# ADR-{name.group(1)}: <the choice>".')
        parts = sections(lines)
        have = {t: (n, body.strip()) for t, n, body in parts}
        for s in SECTIONS:
            if s not in have:
                add(p, 1, "SECTION", f'no "## {s}".')
            elif not have[s][1]:
                add(p, have[s][0], "SECTION", f'"## {s}" has no content.')
        order = [t for t, _, _ in parts if t in SECTIONS]
        if order != [s for s in SECTIONS if s in order]:
            add(p, 1, "SECTION", f"the order must be: {', '.join(SECTIONS)}.")
        at, status = have.get("Status", (1, ""))
        if status and not STATUS.fullmatch(status):
            add(p, at, "STATUS", f'"{status.splitlines()[0]}" is not a status of the template.')
        if name:
            if name.group(1) in statuses:
                add(p, 1, "NUMBER", f"{statuses[name.group(1)][0].name} has the same number.")
            else:
                statuses[name.group(1)] = (p, at, status)
        at, day = have.get("Date", (1, ""))
        if day:
            try:
                ok = date.fromisoformat(day).isoformat() == day
            except ValueError:
                ok = False
            if not ok:
                add(p, at, "DATE", f'"{day.splitlines()[0]}" is not a date in the form YYYY-MM-DD.')
        at, options = have.get("Alternatives Considered", (1, ""))
        if options and not re.search(r"^\*\*No alternative recorded:\*\* *\S", options, re.MULTILINE):
            blocks = re.split(r"^### +", options, flags=re.MULTILINE)[1:]
            if not blocks:
                add(p, at, "ALTERNATIVE", 'no "### <option>", and no "**No alternative recorded:** <reason>".')
            for b in blocks:
                if not re.search(r"^[-*] Rejected: *\S", b, re.MULTILINE):
                    add(p, at, "ALTERNATIVE", f'"{b.splitlines()[0]}" has no "- Rejected: <reason>".')
        at, sources = have.get("Sources", (1, ""))
        for line in sources.splitlines():
            for message in lost_sources(root, line):
                add(p, at, "SOURCE", message)
        for n, line in enumerate(lines, 1):
            if m := FIELD.search(line) or PLACEHOLDER.search(re.sub(r"`[^`]*`", "", line)):
                add(p, n, "PLACEHOLDER", f'"{m.group()}" is not final text.')
        if len(lines) > MAX_LINES:
            add(
                p,
                MAX_LINES + 1,
                "LONG",
                f"{len(lines)} lines. The maximum is {MAX_LINES}. Name the design in Sources, and do not copy it.",
            )
    for number, (p, at, status) in statuses.items():
        new = status.startswith("Accepted")
        for other in re.findall(r"ADR-(\d{4})", status):
            back = f"{'Superseded by' if new else 'Supersedes'} ADR-{number}"
            if other not in statuses:
                add(p, at, "SUPERSEDE", f"ADR-{other} does not exist.")
                continue
            there = statuses[other][2]
            replaced = not new and there.startswith(
                ("Superseded", "Deprecated")
            )  # its new status no longer names this one
            if not replaced and not (
                there.startswith("Superseded by" if new else "Accepted. Supersedes") and f"ADR-{number}" in there
            ):
                add(p, at, "SUPERSEDE", f'the status of ADR-{other} must say "{back}".')
    return found


def lost_sources(root: Path, line: str) -> list[str]:
    """Each path in backticks must exist: in the commit that the line names, else in the working tree."""
    tokens = re.findall(r"`([^`]+)`", line)
    commits = [t for t in tokens if COMMIT.fullmatch(t)]
    lost = [
        f"{c} is not a commit of this repository."
        for c in commits
        if git(root, "cat-file", "-e", f"{c}^{{commit}}") is None
    ]
    if lost:
        return lost
    for path in (re.sub(r":\d+(-\d+)?$", "", t) for t in tokens):
        if not PATH.fullmatch(path):
            continue
        if commits and git(root, "cat-file", "-e", f"{commits[0]}:{path.rstrip('/')}") is None:
            lost.append(f"{path} is not in commit {commits[0]}.")
        elif not commits and not (root / path).exists():
            lost.append(f"{path} does not exist. If an old commit has it, name the commit.")
    return lost


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("find")
    sub.add_parser("lint").add_argument("folder", type=Path)
    a = p.parse_args(argv)
    if a.command == "find":
        return cmd_find(repo_root(Path.cwd()))
    if not a.folder.is_dir():
        print(f"{a.folder} is not a folder.")
        return 2
    found = lint(a.folder.resolve())
    print("\n".join([*found, f"errors={len(found)}"]))
    return 1 if found else 0


if __name__ == "__main__":
    with contextlib.suppress(AttributeError, ValueError):  # "| head" must not cause a traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())

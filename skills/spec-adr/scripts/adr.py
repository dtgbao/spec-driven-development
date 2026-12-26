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
LABELS = ("Status", "Context", "Decision", "Rejected", "Consequences", "Links")  # Links is optional
LABEL = re.compile(r"\*\*([A-Z][A-Za-z ]*):\*\* ?(.*)$")
HEAD = re.compile(r"(.+?) · \*\*Date:\*\* (\S+(?: \S+){0,2}?)(?: · (Supersedes ADR-\d{4}(?:, ADR-\d{4})*))?")
STATUS = re.compile(r"Proposed|Accepted|Deprecated|Superseded by ADR-\d{4}")
PLACEHOLDER = re.compile(r"\b(TBD|TODO|FIXME|XXX)\b|\?\?\?|<[A-Za-z][^<>=\n]* [^<>=\n]*>")  # not in inline code
FIELD = re.compile(r"<(?:number|name|path|commit|Option|YYYY-MM-DD)>")  # a field of the template, also in inline code
OPTION = re.compile(r"- \*\*[^*]+:\*\* \S")
LINK = re.compile(r"- \S.*: https://\S+")
MAX_SENTENCES = 3
MAX_LINES = 30


def git(root: Path, *args: str) -> str | None:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return r.stdout if r.returncode == 0 else None


def repo_root(start: Path) -> Path:
    out = git(start, "rev-parse", "--show-toplevel")
    return Path(out.strip()) if out else start


def parts(lines: list[str]) -> list[tuple[str, int, str]]:
    """Each label at the start of a line: (label, line, text). The text goes on to the next label."""
    out: list[tuple[str, int, str]] = []
    for n, line in enumerate(lines, 1):
        if m := LABEL.match(line):
            out.append((m[1], n, m[2] + "\n"))
        elif out:
            label, at, text = out[-1]
            out[-1] = (label, at, text + line + "\n")
    return [(label, at, text.strip()) for label, at, text in out]


def sentences(text: str) -> int:
    """A period in inline code or in a number does not end a sentence."""
    return len(re.findall(r"[.!?](?=\s|$)", re.sub(r"`[^`]*`", "x", text)))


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
    return status.group(1).split(" · ")[0].strip() if status else "?", (
        title.group(1) or title.group(2)
    ).strip() if title else path.stem


def cmd_find(root: Path) -> int:
    found = adr_folders(root) or {DEFAULT: []}
    for folder, files in found.items():
        numbers = [m.group(1) for p in files if (m := FILE.fullmatch(p.name))]
        width = len(numbers[-1]) if numbers else 4
        texts = [(p.name, p.read_text(encoding="utf-8", errors="replace")) for p in files]
        ours = all(
            NAME.fullmatch(name) and TITLE.match(text) and re.search(r"(?m)^\*\*Status:\*\* .* · \*\*Date:\*\* ", text)
            for name, text in texts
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
        labels = parts(lines)
        have = {label: (n, text) for label, n, text in labels}
        for label in LABELS:
            if label not in have and label != "Links":
                add(p, 1, "LABEL", f'no "**{label}:**".')
            elif label in have and not have[label][1]:
                add(p, have[label][0], "LABEL", f'"**{label}:**" has no content.')
        for label, n, _ in labels:
            if label not in LABELS:
                add(p, n, "LABEL", f'"**{label}:**" is not a label of the template: {", ".join(LABELS)}.')
        order = [label for label, _, _ in labels if label in LABELS]
        if order != [label for label in LABELS if label in order]:
            add(p, 1, "LABEL", f"each label occurs one time, in this order: {', '.join(LABELS)}.")
        for n, line in enumerate(lines[1:], 2):
            if line.startswith("#"):
                add(p, n, "LABEL", "a heading takes space. The template has only the title and the labels.")
        at, text = have.get("Status", (1, ""))
        m = HEAD.fullmatch(text)
        status = f"{m[1]}{'. ' + m[3] if m[3] else ''}" if m else text
        if text and not (m and STATUS.fullmatch(m[1]) and (not m[3] or m[1] == "Accepted")):
            add(
                p,
                at,
                "STATUS",
                'the line must be "**Status:** <status> · **Date:** <YYYY-MM-DD>". The status is Proposed, Accepted, '
                'Deprecated or "Superseded by ADR-0002". After an accepted date, " · Supersedes ADR-0001" can follow.',
            )
        if name:
            if name.group(1) in statuses:
                add(p, 1, "NUMBER", f"{statuses[name.group(1)][0].name} has the same number.")
            else:
                statuses[name.group(1)] = (p, at, status)
        if m:
            try:
                ok = date.fromisoformat(m[2]).isoformat() == m[2]
            except ValueError:
                ok = False
            if not ok:
                add(p, at, "DATE", f'"{m[2]}" is not a date in the form YYYY-MM-DD.')
        for label in ("Context", "Decision"):
            at, text = have.get(label, (1, ""))
            if (k := sentences(text)) > MAX_SENTENCES or re.search(r"^[-*] ", text, re.MULTILINE):
                add(p, at, "LONG", f'"**{label}:**" has {k} sentences. Use {MAX_SENTENCES} or fewer, and no list.')
        at, text = have.get("Rejected", (1, ""))
        if text and not re.fullmatch(r"No alternative recorded: \S.*", text):
            for line in text.splitlines():
                if line.strip() and not OPTION.match(line):
                    add(
                        p,
                        at,
                        "REJECTED",
                        'each option is one line "- **<option>:** <why it lost>". With no option in a source, write '
                        '"**Rejected:** No alternative recorded: <reason>".',
                    )
                    break
        at, text = have.get("Consequences", (1, ""))
        if text and not all(l.startswith("- ") for l in text.splitlines() if l.strip()):
            add(p, at, "CONSEQUENCE", 'write each consequence as one "- " line.')
        at, text = have.get("Links", (1, ""))
        for line in text.splitlines():
            if line.strip() and not LINK.fullmatch(line.strip()):
                add(
                    p,
                    at,
                    "LINK",
                    f'"{line.strip()[:60]}" is not "- <title>: https://…". Links has only pages of the web.',
                )
        for n, line in enumerate(lines, 1):
            if ".specs/" in line:
                add(
                    p,
                    n,
                    "SPEC_FILE",
                    "Git can ignore .specs/, so a reader cannot open the file. Write the fact itself.",
                )
            if m := FIELD.search(line) or PLACEHOLDER.search(re.sub(r"`[^`]*`", "", line)):
                add(p, n, "PLACEHOLDER", f'"{m.group()}" is not final text.')
        if len(lines) > MAX_LINES:
            add(p, MAX_LINES + 1, "LONG", f"{len(lines)} lines. The maximum is {MAX_LINES}. Do not copy the design.")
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

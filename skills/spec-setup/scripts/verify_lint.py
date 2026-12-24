#!/usr/bin/env python3
"""Lint a verify-<app> skill: the skill that starts the running app and drives it as a user does.

  verify_lint.py FOLDER

Output: file:line severity RULE message. The exit code is 1 if there is an error.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import re
import signal
import sys
from pathlib import Path

SECTIONS = ("Launch", "Doctor", "Drive", "Evidence", "Cleanup")
WITH_COMMAND = ("Launch", "Doctor", "Drive", "Cleanup")
FEATURE_SECTIONS = ("Sub-features", "How to get to it", "Driving it", "Gotchas")
PLACEHOLDER = re.compile(
    r"\b(TBD|TODO|FIXME|XXX)\b|\?\?\?|<(?=\S)[^<>\n]*(?: |…)[^<>\n]*(?<=\S)>|<(?:app|App|surface)>"
)
HTML = re.compile(r"</|/>|=[\"']")  # an element of the page, not a placeholder of the template
KILL_BY_NAME = re.compile(r"\b(pkill|killall|taskkill\s+/im)\b", re.IGNORECASE)
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def sections(text: str) -> dict[str, tuple[int, str]]:
    """Each ## part: title -> (line, body). A heading in a code fence is not a part."""
    out: dict[str, tuple[int, str]] = {}
    title, fence = None, ""
    for n, line in enumerate(text.splitlines(), 1):
        m = re.match(r"\s*(```+|~~~+)", line)
        if m and (not fence or m.group(1).startswith(fence)):
            fence = "" if fence else m.group(1)
        if not fence and (h := re.match(r"##\s+(.+?)\s*$", line)):
            title = h.group(1)
            out[title] = (n, "")
        elif title:
            out[title] = (out[title][0], out[title][1] + line + "\n")
    return out


def lint(folder: Path) -> list[str]:
    found: list[str] = []

    def add(path: Path, line: int, rule: str, message: str) -> None:
        found.append(f"{path.relative_to(folder).as_posix()}:{line} error {rule} {message}")

    def parts(path: Path, text: str, names: tuple[str, ...]) -> dict[str, tuple[int, str]]:
        have = sections(text)
        for name in names:
            if name not in have:
                add(path, 1, "SECTION", f'no "## {name}".')
            elif not have[name][1].strip():
                add(path, have[name][0], "SECTION", f'"## {name}" has no content.')
        return have

    skill = folder / "SKILL.md"
    if not skill.is_file():
        return [f"SKILL.md:1 error NAME {folder} has no SKILL.md."]
    text = skill.read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    meta = dict(re.findall(r"^([\w-]+):[ \t]*(.*)$", head.group(1), re.MULTILINE)) if head else {}
    if meta.get("name") != folder.name or not re.fullmatch(r"verify-[a-z0-9]+(-[a-z0-9]+)*", folder.name):
        add(
            skill,
            1,
            "NAME",
            f'the name is "{meta.get("name", "")}" and the folder is "{folder.name}". Both must be the same "verify-<app>".',
        )
    if len(meta.get("description", "").split()) < 8:
        add(skill, 1, "DESCRIPTION", "the description must name the app, its surface and when to use the skill.")
    have = parts(skill, text, SECTIONS)
    for name in WITH_COMMAND:
        if name in have and have[name][1].strip() and "```" not in have[name][1]:
            add(skill, have[name][0], "COMMAND", f'"## {name}" has no code block with its commands.')
    for name, label in (("Launch", "Ready"), ("Doctor", "Good")):
        if name in have and not re.search(rf"\*\*{label}:\*\*\s*\S", have[name][1]):
            add(skill, have[name][0], "READY", f'"## {name}" has no "**{label}:** <what shows it>".')

    index = folder / "features" / "README.md"
    features = sorted(p for p in (folder / "features").glob("*.md") if p != index)
    if not index.is_file():
        add(skill, 1, "FEATURES", "no features/README.md. It is the feature map.")
    else:
        links = set(LINK.findall(index.read_text(encoding="utf-8")))
        for p in features:
            if p.name not in links:
                add(index, 1, "FEATURES", f"no link to {p.name}.")
    if not features:
        add(skill, 1, "FEATURES", "no feature file in features/. Write the 3 to 5 most important features.")
    for p in features:
        parts(p, p.read_text(encoding="utf-8"), FEATURE_SECTIONS)

    for p in sorted(folder.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        if p.suffix != ".md":
            name = p.relative_to(folder).as_posix()
            if name not in text:
                add(skill, 1, "HELPER", f"{name} has no call in SKILL.md.")
            with p.open("rb") as f:
                script = f.read(2) == b"#!"
            if script and not os.access(p, os.X_OK):
                found.append(f"{name}:1 error HELPER the script is not executable. Run: chmod +x {name}")
            continue
        body = p.read_text(encoding="utf-8")
        for n, line in enumerate(body.splitlines(), 1):
            if (m := PLACEHOLDER.search(line)) and not HTML.search(m.group()):
                add(p, n, "PLACEHOLDER", f'"{m.group()}" is not final text.')
            if m := KILL_BY_NAME.search(line):
                add(
                    p,
                    n,
                    "KILL",
                    f'"{m.group()}" stops each process with that name, also those of the user. Stop the process id that Launch started.',
                )
            for link in LINK.findall(line):
                if not re.match(r"[a-z]+:", link) and not (p.parent / link).exists():
                    add(p, n, "LINK", f"{link} does not exist.")
    return found


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("folder", type=Path)
    found = lint(p.parse_args(argv).folder.resolve())
    print("\n".join([*found, f"errors={len(found)}"]))
    return 1 if found else 0


if __name__ == "__main__":
    with contextlib.suppress(AttributeError, ValueError):  # "| head" must not cause a traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())

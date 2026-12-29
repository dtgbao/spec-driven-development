#!/usr/bin/env python3
"""Lint the artifacts of one spec. Standard library only.

Usage: spec_lint.py SPEC_DIR [--only requirements|bugfix|design|tasks] [--json]
Output: file:line error RULE message
Exit code: 0 no error, 1 one or more errors, 2 wrong usage.
It checks only the form and the links that the next step reads. The templates have the guidance.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import re
import signal
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

ORDER = ["requirements", "bugfix", "design", "tasks"]

# The form of a document -> its checked sections: [(name, title pattern, reason)]
BUG_REASON = "The tests prove this group."
MANDATORY = {
    "requirements": [
        ("Introduction", r"introduction", "It holds the confirmed intent."),
        ("Requirements", r"requirements", "It holds the criteria that all later artifacts cite."),
    ],
    "bugfix": [
        ("Introduction", r"introduction", "It holds the symptom and the reproduction steps."),
        ("Current Behavior", r"current behavior", BUG_REASON),
        ("Expected Behavior", r"expected behavior", BUG_REASON),
        ("Unchanged Behavior", r"unchanged behavior", BUG_REASON),
    ],
    "design": [
        ("Overview", r"overview", "It states the solution in a few lines."),
        ("Architecture", r"architecture", "It shows where the change is."),
        ("Flows", r"flows", "It names each flow, and each flow has its own part."),
    ],
    "design-high": [
        ("Overview", r"overview", "It states the solution in a few lines."),
        ("Architecture", r"architecture", "It shows the systems."),
        ("Components and Interfaces", r"components and interfaces", "The tasks implement these parts."),
        ("Testing Strategy", r"testing strategy", "It holds the seams and the test cases."),
    ],
    "design-bugfix": [
        ("Overview", r"overview", "It states the fix in a few lines."),
        ("Bug Details", r"bug details", "It locates the defect."),
        ("Root Cause", r"(hypothesized )?root cause", "The fix must remove the cause, not the symptom."),
        ("Fix Implementation", r"fix implementation", "It states the smallest change that removes the cause."),
        ("Testing Strategy", r"testing strategy", "It holds the seams and the test cases."),
    ],
    "tasks": [("Tasks", r"tasks|implementation tasks", "It holds the slices.")],
}
KINDS = ("behavior", "guard", "setup", "e2e", "final", "verify-skill", "verify-app")
VERIFY_GROUP = "App Verification"  # the V cases that spec-e2e does in the running app
VERIFY_SKILL = re.compile(r"\bverify-[a-z0-9][a-z0-9-]*")
# The parts of each flow, from high to low. The optional ones are for a flow with a screen, and a change that other code reads.
FLOW_PARTS = ("User Interface", "Files", "Call Tree", "Implementation", "Test Cases", "Blast Radius")
FLOW_OPTIONAL = ("User Interface", "Blast Radius")
FILE_PARTS = {"files", "project files", "design approach"}  # the parts with a file tree
SEAM_LINE = re.compile(r"\bthrough (.+?)(?: \((small|medium|large)\))?:?\s*$", re.IGNORECASE)  # above a list of cases
NEW_FILE = re.compile(r"(?!---\s|\+\+\+\s)[+!-].*\w")  # a line of a file tree with a sign
TREE_LINE = re.compile(r"([+!-]?)([\s│├└─|`-]*)(\S.*)")  # the sign, the branches and the name of a file or a folder
ID = r"\d+\.\d+"


@dataclass
class Finding:
    file: str
    line: int
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.file}:{self.line} error {self.rule} {self.message}"


@dataclass
class Section:
    level: int
    title: str
    line: int  # 1-based line of the heading
    end: int  # last line of the section, sub-sections included


@dataclass
class Criterion:
    id: str
    text: str
    line: int
    group: str = ""  # bugfix: current, expected, unchanged


@dataclass
class Task:
    id: str
    title: str
    line: int
    state: str
    optional: bool = False
    heading: bool = False
    body: list[tuple[int, str]] = field(default_factory=list)
    fields: dict[str, str] = field(default_factory=dict)
    acceptance: list[str] = field(default_factory=list)
    subtasks: list[tuple[str, str, int]] = field(default_factory=list)
    checks: dict[str, list[str]] = field(default_factory=dict)  # of the final task: lint, format and types commands
    optional_steps: list[str] = field(default_factory=list)  # steps marked "*", such as "- [ ] 2.3* …"

    def ids(self, key: str) -> list[str]:
        return re.findall(ID, self.fields.get(key, ""))

    @property
    def requirements(self) -> list[str]:
        return self.ids("requirements") + self.ids("bugfix")

    @property
    def files(self) -> list[str]:
        """Each file that the task can change, its test files included."""
        return list(dict.fromkeys(self.paths("files") + self.tests))

    @property
    def tests(self) -> list[str]:
        """The test files. The task names them, because each language has its own names. One can also hold the code."""
        return self.paths("tests")

    def paths(self, key: str) -> list[str]:
        raw = re.sub(r"\([^)]*\)", "", self.fields.get(key, ""))
        return [re.sub(r"^\./", "", f.strip().strip("`")) for f in raw.split(",") if f.strip().strip("`")]

    @property
    def verify(self) -> str:
        return self.command("verify")

    @property
    def start(self) -> str:
        return self.command("start")

    def command(self, key: str) -> str:
        raw = self.fields.get(key, "").strip()
        m = re.search(r"(`+)(.+?)\1", raw)
        return (m.group(2) if m else raw).strip()

    @property
    def text(self) -> str:
        return "\n".join([self.title] + [t for _, t in self.body])


class Doc:
    """One Markdown file with its sections. Code fences are not structure."""

    def __init__(self, path: Path):
        self.path = path
        self.name = path.name
        self.lines = path.read_text(encoding="utf-8").splitlines()
        self.code: set[int] = set()
        self.diagrams: set[int] = set()  # lines of Mermaid, where "--" is an arrow
        fence, mermaid = None, False
        for n, line in enumerate(self.lines, 1):
            m = re.match(r"\s*(```+|~~~+)", line)
            if fence:
                self.code.add(n)
                if mermaid:
                    self.diagrams.add(n)
                if m and m.group(1).startswith(fence):
                    fence = None
            elif m:
                fence, mermaid = m.group(1), "mermaid" in line
                self.code.add(n)
        self.sections: list[Section] = []
        for n, line in self.prose():
            m = re.match(r"(#{1,6})\s+(.*?)\s*#*$", line)
            if m:
                self.sections.append(Section(len(m.group(1)), m.group(2), n, len(self.lines)))
        for i, s in enumerate(self.sections):
            for later in self.sections[i + 1 :]:
                if later.level <= s.level:
                    s.end = later.line - 1
                    break

    def prose(self, start: int = 1, end: int | None = None):
        for n in range(start, (end or len(self.lines)) + 1):
            if n not in self.code:
                yield n, self.lines[n - 1]

    def find(self, pattern: str, levels=(2, 3)) -> Section | None:
        for s in self.sections:
            if s.level in levels and re.fullmatch(pattern + r"(\s*\(.*\))?", s.title.strip(), re.IGNORECASE):
                return s
        return None

    def body(self, s: Section) -> str:
        return re.sub(r"\n\s*---\s*$", "\n", "\n".join(self.lines[s.line : s.end]))

    def children(self, s: Section) -> list[Section]:
        return [c for c in self.sections if s.line < c.line <= s.end]


def success_criteria(doc: Doc) -> list[str]:
    """The items of the quality bar: `Flow: …`, `Typical input: …` and `Result: …`."""
    part = doc.find(r"success criteria", (3,))
    label = r"(?m)^\s*[-*]\s+\*\*(Flow|Typical input|Result):?\*\*:?[ \t]*(\S.*)"
    return [f"{kind}: {text}" for kind, text in (re.findall(label, doc.body(part)) if part else [])]


def parse_criteria(doc: Doc, bugfix: bool) -> list[Criterion]:
    out: list[Criterion] = []
    current: Criterion | None = None
    req, group, in_criteria = None, "", False
    for n, line in doc.prose():
        head = re.match(r"(#{1,6})\s+(.*)", line)
        if head:
            current = None
            title = head.group(2)
            m = re.match(r"Requirement\s+(\d+)", title, re.IGNORECASE)
            if m:
                req, in_criteria = m.group(1), False
            elif re.match(r"Acceptance Criteria", title, re.IGNORECASE):
                in_criteria = True
            elif bugfix:
                m = re.match(r"(Current|Expected|Unchanged) Behavior", title, re.IGNORECASE)
                group = m.group(1).lower() if m else ""
                req = {"current": "1", "expected": "2", "unchanged": "3"}.get(group)
                in_criteria = bool(m)
            elif len(head.group(1)) <= 2:
                req, in_criteria = None, False
            continue
        m = re.match(r"\s*(?:[-*]\s+)?\**(\d+\.\d+)\**[.:)]?\**\s+(.*)", line)
        short = re.match(r"\s{0,3}(\d+)[.)]\s+(.*)", line) if in_criteria and req else None
        if m and (in_criteria or req):
            current = Criterion(m.group(1), m.group(2).strip(), n, group)
            out.append(current)
        elif short:
            current = Criterion(f"{req}.{short.group(1)}", short.group(2).strip(), n, group)
            out.append(current)
        elif not line.strip() or line.lstrip().startswith(("**", "|", "---")):
            current = None
        elif current:
            current.text += " " + line.strip()
    return out


def parse_tasks(doc: Doc) -> list[Task]:
    """Read top-level tasks. Reads the two formats: a checkbox, or a '### N.' heading."""
    tasks: list[Task] = []
    cur: Task | None = None
    in_accept = False
    area = doc.find(r"tasks|implementation tasks", (2,))
    start, end = (area.line + 1, area.end) if area else (1, len(doc.lines))
    for n, line in doc.prose(start, end):
        top = re.match(r"- \[(.)\](\*?) (\d+)\.(?!\d)(\*?)\s+(.*)", line)
        head = re.match(r"###\s+(?:Task\s+)?(\d+)[.:]\s+(.*)", line)
        sub = re.match(r"\s*- \[(.)\](\*?) (\d+\.\d+)\.?(\*?)\s+(.*)", line)
        if top:
            cur = Task(top.group(3), top.group(5).strip(), n, top.group(1), bool(top.group(2) or top.group(4)))
            tasks.append(cur)
            in_accept = False
            continue
        if head:
            cur = Task(head.group(1), head.group(2).strip(), n, " ", heading=True)
            tasks.append(cur)
            in_accept = False
            continue
        if re.match(r"#{1,3}\s", line):
            cur = None
        if cur is None:
            continue
        if not line.strip():
            continue
        if (
            not sub
            and not cur.heading
            and not line.startswith((" ", "\t", "_"))
            and not re.match(r"\**Acceptance", line, re.IGNORECASE)
        ):
            continue  # a checkpoint line between two tasks
        if line.strip() == "---":
            continue
        cur.body.append((n, line))
        if sub:
            if cur.heading:  # a heading has no checkbox, so its state is that of its first open step
                cur.state = sub.group(1) if not cur.subtasks or cur.state == "x" else cur.state
            if sub.group(2) or sub.group(4):
                cur.optional_steps.append(sub.group(3))
            cur.subtasks.append((sub.group(3), sub.group(5).strip(), n))
            in_accept = False
            continue
        f = re.match(r"\s*(?:- )?_([A-Z][A-Za-z ]*?):\s*(.*)_\s*(?:\(.*\))?$", line)
        if f:
            key = f.group(1).strip().lower()
            old = cur.fields.get(key)
            cur.fields[key] = f"{old}, {f.group(2)}" if old else f.group(2).strip()
            in_accept = False
            continue
        a = re.match(r"\s*(?:- )?\**Acceptance( criteria)?:\**:?\s*(.*)", line, re.IGNORECASE)
        if a:
            in_accept = True
            if a.group(2).strip():
                cur.acceptance.append(a.group(2).strip())
        elif in_accept and re.match(r"- " if cur.heading else r"\s{4,}- ", line):
            cur.acceptance.append(line.strip()[2:])
        else:
            in_accept = False
    add_details(doc, tasks)
    return tasks


CHECK_KINDS = ("lint", "format", "types")


def check_form(checks) -> str:
    """What is wrong with the "checks" of the final task."""
    form = '"checks" must be {"lint": ["<command>"], "format": [...], "types": [...]}'
    if not isinstance(checks, dict) or set(checks) - set(CHECK_KINDS):
        return form
    good = all(isinstance(v, list) and v and all(isinstance(c, str) and c.strip() for c in v) for v in checks.values())
    return "" if good else form


def add_details(doc: Doc, tasks: list[Task]) -> None:
    """The "details" of the JSON block are fields of the task. The case IDs come from the checkboxes."""
    _, start, data, _ = graph_json(doc)
    details = data.get("details") if isinstance(data, dict) else None
    for t in tasks:
        info = details.get(t.id) if isinstance(details, dict) else None
        info = info if isinstance(info, dict) else {}  # the case IDs still come from the steps
        if not check_form(info.get("checks", {})):
            t.checks = info.get("checks", {})
        join = lambda v: ", ".join(map(str, v)) if isinstance(v, list) else str(v)
        text = re.sub(r"\[R\d+ P\d-\d+\]", "", t.text)  # a review finding, for example [R1 P4-2], is not property P4
        checks = r"|V\d+" if info.get("kind") == "verify-app" else ""  # in another task, "V2" can be a version
        ids = dict.fromkeys(re.findall(rf"\b(?:TC-\d+|P\d+{checks})\b", text))
        parts = info.get("design") or []
        info = dict(info, design="; ".join([*(parts if isinstance(parts, list) else [str(parts)]), *ids]))
        for key in ("verify", "start"):
            if info.get(key):
                tick = "``" if "`" in str(info[key]) else "`"
                info[key] = f"{tick}{info[key]}{tick}"
        for key in ("kind", "design", "files", "tests", "verify", "start"):
            name = key.replace("_", " ")
            if info.get(key):
                t.fields[name] = join(info[key])
                t.body.append((start, f"- _{name.capitalize()}: {t.fields[name]}_"))


def parse_cases(doc: Doc) -> dict[str, tuple[int, list[str]]]:
    """Test cases: TC id -> (line, [seam, scenario, expected, criteria]). Reads a list item or a table row.
    A list item gets its seam from the line that introduces the list: "through `Library` (small):" in a design with
    flows, else "(S1)"."""
    out: dict[str, tuple[int, list[str]]] = {}
    seam, by_name = "", bool(flows(doc))
    for n, line in doc.prose():
        item = re.match(r"\s*[-*]\s+\**(TC-\d+)\**:?\**:?\s+(.*)", line)
        if item:
            text, _, crits = item.group(2).strip().rpartition(" (")
            if not text or not crits.endswith(")"):
                text, crits = item.group(2).strip(), ""
            scenario, _, expected = (p.strip() for p in re.sub(r"\s->\s", " → ", text, count=1).partition(" → "))
            out.setdefault(item.group(1), (n, [seam, scenario, expected, crits.rstrip(")")]))
        elif line.startswith("#"):
            seam = ""
        elif not re.match(r"\s*[-*|]", line) and by_name and (m := SEAM_LINE.search(line)):
            seam = m.group(1)
        elif not re.match(r"\s*[-*|]", line) and not by_name and re.search(r"\bS\d+\b", line):
            seam = ", ".join(re.findall(r"\bS\d+\b", line))
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells and re.fullmatch(r"[`*]*(TC-\d+)[`*]*", cells[0]):
            out.setdefault(cells[0].strip("`*"), (n, cells[1:]))
    return out


def parse_checks(doc: Doc) -> dict[str, tuple[int, list[str]]]:
    """The cases of App Verification: V id -> (line, [skill, flow, expected, criteria]).
    A case gets its skill from the line that introduces the list."""
    out: dict[str, tuple[int, list[str]]] = {}
    areas, skill = [s for s in doc.sections if s.title.strip().lower() == VERIFY_GROUP.lower()], ""
    for n, line in (l for area in areas for l in doc.prose(area.line + 1, area.end)):
        item = re.match(r"\s*[-*]\s+\**(V\d+)\**:?\**:?\s+(.*)", line)
        if item:
            text, _, crits = item.group(2).strip().rpartition(" (")
            if not text or not crits.endswith(")"):
                text, crits = item.group(2).strip(), ""
            flow, _, expected = (p.strip() for p in re.sub(r"\s->\s", " → ", text, count=1).partition(" → "))
            out.setdefault(item.group(1), (n, [skill, flow, expected, crits.rstrip(")")]))
        elif not re.match(r"\s*[-*|]", line) and (m := VERIFY_SKILL.search(line)):
            skill = m.group()
    return out


def parse_table(doc: Doc, area: Section, *columns: str) -> list[tuple[int, dict[str, str]]] | None:
    """The rows of the first table of a section that has these columns: [(line, {column: cell})]. None: no such table."""
    rows, head = None, []
    for n, line in doc.prose(area.line + 1, area.end):
        if not line.lstrip().startswith("|"):
            if rows is not None:
                break
            head = []
            continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if not head:
            head = [c.strip("*` ").lower() for c in cells]
            rows = [] if set(columns) <= set(head) else None
        elif rows is not None and not re.match(r"[|\s:-]+$", line):
            rows.append((n, dict(zip(head, cells))))
    return rows


def code_lines(doc: Doc, area: Section, language: str | None = None) -> list[tuple[int, str]]:
    """The lines in the code blocks of a section, with no comment. With LANGUAGE, only the blocks of that language."""
    lines, inside = [], False
    for n in (n for n in range(area.line + 1, area.end + 1) if n in doc.code):
        if m := re.match(r"\s*(?:```+|~~~+)\s*(\w*)", doc.lines[n - 1]):
            inside = language in (None, m.group(1))
        elif inside and (line := re.sub(r"\s+(#|//)\s.*", "", doc.lines[n - 1])).strip():
            lines.append((n, line))
    return lines


def top_folders(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """The folders at the root of a file tree: [(line, name)]. A first line "." is the root itself."""
    found, root = [], None
    for n, line in lines:
        m = TREE_LINE.match(line)
        if not m or not re.match(r"[\w@.(\[-]", m.group(3)):
            continue
        column, name = m.start(3), m.group(3).split()[0]
        if name in (".", "./"):
            continue
        root = column if root is None else min(root, column)
        if column == root and "/" in name:
            found.append((n, name.removeprefix("./").split("/")[0]))
    return found


def tree_paths(lines: list[tuple[int, str]]) -> list[tuple[int, str, str]]:
    """Each line of a file tree: (line, sign, path). What is below a new folder is new. A folder ends with "/"."""
    found: list[tuple[int, str, str]] = []
    above: list[tuple[int, str, str]] = []  # the column, the sign and the path of each open folder
    for n, line in lines:
        m = TREE_LINE.match(line)
        if not m or not re.match(r"[\w@.(\[<-]", m.group(3)):
            continue
        name = m.group(3).split()[0].removeprefix("./")
        if name in (".", ""):
            continue
        while above and above[-1][0] >= m.start(3):
            above.pop()
        path = (above[-1][2] if above else "") + name
        sign = m.group(1) or ("+" if above and above[-1][1] == "+" else "")
        found.append((n, sign, path))
        if name.endswith("/"):
            above.append((m.start(3), sign, path))
    return found


def folder_paths(lines: list[tuple[int, str]]) -> list[str]:
    """Each folder of the tree that the user selected."""
    paths = [p if p.endswith("/") else p.rpartition("/")[0] for _, _, p in tree_paths(lines)]
    return list(dict.fromkeys(p.rstrip("/") for p in paths if p))


def not_selected(path: str, tree: list[str]) -> str | None:
    """The first folder of a new file that the selected tree does not have. A folder with no folder below it is free:
    the design divides it. A name such as <feature> stands for each name."""
    parts, level = path.split("/")[:-1], [t.split("/") for t in tree]
    if parts and (parts[0] == "docs" or parts[0].startswith(".")):
        return None
    for i, part in enumerate(parts):
        below = [t for t in level if len(t) > i]
        if not below:
            return None
        forms = {t[i]: ".+".join(map(re.escape, re.split(r"<[^>]*>", t[i]))) for t in below}
        level = [t for t in below if t[i] == part] or [t for t in below if re.fullmatch(forms[t[i]], part)]
        if not level:
            return "/".join(parts[: i + 1])
    return None


def app_title(app: str) -> str:
    """The name of an app in design.md: "server" -> "Server". A name with a capital letter stays, such as "iOS"."""
    return app if app != app.lower() else app[:1].upper() + app[1:]


def approach_apps(doc: Doc) -> list[list[str]]:
    """The apps of Design Approach. Each one has its line "**Server:** Layered" and its Why and Rejected items."""
    area, apps = doc.find(r"design approach", (3,)), []
    for _, line in doc.prose(area.line + 1, area.end) if area else ():
        if re.match(r"\*\*[^*]+:\*\*|\*\*[^*]+\*\*:", line.strip()):
            apps.append([line.strip()])
        elif apps and re.match(r"[-*] \*\*(Why|Rejected):?\*\*", line):
            apps[-1].append(line[2:].strip())
    return apps


def approach_lines(doc: Doc) -> list[str]:
    """What Design Approach says: one line for each app with its reasons, or the first line."""
    if apps := approach_apps(doc):
        return [". ".join(part.replace("**", "").rstrip(".") for part in app) + "." for app in apps]
    area = doc.find(r"design approach", (3,))
    text = [line.strip() for _, line in doc.prose(area.line + 1, area.end)] if area else []
    return [line for line in text if line and not line.startswith(("|", "#", "---"))][:1]


FLOW_COLUMNS = ("flow", "trigger", "data in", "data out")


def flows(doc: Doc) -> dict[str, Section | None]:
    """The flows of the table Flows: the name in lower case -> its "##" part. None: the flow has no part.
    A bugfix has none: its code is in Fix Implementation, and its cases are in Testing Strategy."""
    table = None if doc.find(r"fix implementation", (2,)) else doc.find(r"flows")
    rows = (parse_table(doc, table, *FLOW_COLUMNS) if table else None) or []
    parts = {s.title.replace("`", "").strip().lower(): s for s in reversed(doc.sections) if s.level == 2}
    names = [row["flow"].strip("*` ").lower() for _, row in rows]
    return {name: parts.get(name) for name in names if name}


def flow_part(doc: Doc, flow: Section | None, title: str) -> Section | None:
    """One of FLOW_PARTS of a flow."""
    children = doc.children(flow) if flow else []
    return next((c for c in children if c.level == 3 and c.title.strip().lower() == title.lower()), None)


def flow_functions(doc: Doc, flow: Section | None) -> list[Section]:
    """The functions in the Implementation of a flow."""
    code = flow_part(doc, flow, "Implementation")
    return [c for c in doc.children(code) if c.level == 4] if code else []


def flow_body(doc: Doc, s: Section) -> str:
    """The text of a section. A flow comes without its test cases, because a task names its cases by ID."""
    tests = flow_part(doc, s, "Test Cases") if s in flows(doc).values() else None
    text = doc.body(s)
    if tests:
        text = "\n".join(doc.lines[s.line : tests.line - 1] + doc.lines[tests.end : s.end])
    return re.sub(r"\n\s*---\s*$", "\n", text).strip()


def flow_setup(doc: Doc, line: int) -> str:
    """The data that the cases of one flow share: the text of its Test Cases before the first group.
    LINE is the line of a case. A flow with no group has no shared data."""
    for flow in flows(doc).values():
        s = flow_part(doc, flow, "Test Cases")
        if s and s.line < line <= s.end:
            first = next((c.line for c in doc.children(s)), s.line + 1)
            return "\n".join(doc.lines[s.line : first - 1]).strip()
    return ""


def parse_seams(doc: Doc) -> dict[str, int]:
    """Seam -> its line. A design with flows names a seam above its cases. Another design defines S1 in Seams."""
    out: dict[str, int] = {}
    if flows(doc):
        at = 0
        for n, line in doc.prose():
            if m := re.match(r"\s*[-*]\s+\**TC-\d+", line):
                if at and (seam := SEAM_LINE.search(doc.lines[at - 1])):
                    out.setdefault(seam.group(1), at)
            elif line.startswith("#"):
                at = 0
            elif not re.match(r"\s*[-*|]", line) and SEAM_LINE.search(line):
                at = n
        return out
    for n, line in doc.prose():
        m = re.match(r"\s*(?:[-*]\s+|\|\s*)[`*]*(S\d+)[`*]*\s*(?:[:|(]|\*\*)", line)
        if m:
            out.setdefault(m.group(1), n)
    return out


def seam_sizes(doc: Doc) -> dict[str, str]:
    """S1 -> small, medium or large: the resources that its tests use. Empty if the line names no size."""
    out = {}
    for sid, n in parse_seams(doc).items():
        m = re.search(r"\((small|medium|large)\)", doc.lines[n - 1], re.IGNORECASE)
        out[sid] = m.group(1).lower() if m else ""
    return out


def seams_of(cell: str, seams: dict[str, int]) -> list[str]:
    """The seams that the cell of a case names."""
    return [cell] if cell in seams else [s for s in re.findall(r"S\d+", cell) if s in seams]


def parse_properties(doc: Doc) -> dict[str, tuple[Section, list[str]]]:
    out = {}
    for s in doc.sections:
        m = re.match(r"Property\s+(\d+)\s*[:.—-]", s.title, re.IGNORECASE)
        if m:
            v = re.search(r"\*\*Validates:?\**:?\s*(.*)", doc.body(s))
            out[f"P{m.group(1)}"] = (s, re.findall(ID, v.group(1)) if v else [])
    return out


def blast_parts(doc: Doc) -> list[Section]:
    """Each Blast Radius. A flow has its own one."""
    return [s for s in doc.sections if s.level in (2, 3) and s.title.strip().lower() == "blast radius"]


def parse_proof(doc: Doc) -> list[str]:
    found = [m for s in blast_parts(doc) if (m := re.search(r"\*\*Proof:?\*\*:?\s*(.+)", doc.body(s)))]
    return [case for m in found for case in re.findall(r"TC-\d+", m.group(1))]


def graph_json(doc: Doc):
    """Return (section, first line of the JSON, data or None, error)."""
    s = doc.find(r"task dependency graph", (2,))
    if not s:
        return None, 0, None, None
    start = next((n for n in range(s.line, s.end + 1) if re.match(r"\s*```json", doc.lines[n - 1])), None)
    if start is None:
        return s, s.line, None, "has no ```json block"
    stop = next((n for n in range(start + 1, s.end + 1) if re.match(r"\s*```", doc.lines[n - 1])), s.end + 1)
    try:
        return s, start, json.loads("\n".join(doc.lines[start : stop - 1])), None
    except ValueError as e:
        return s, start, None, f"is not correct JSON ({e})"


def parse_graph(doc: Doc):
    """Return (section, first line of the JSON, waves or None, error)."""
    s, start, data, error = graph_json(doc)
    if data is None:
        return s, start, None, error
    try:
        waves = [(int(w["id"]), [str(t) for t in w["tasks"]]) for w in data["waves"]]
    except (ValueError, KeyError, TypeError) as e:
        return (
            s,
            start,
            None,
            f'is not correct JSON of the form {{"waves": [{{"id": 0, "tasks": ["1"]}}]}} ({type(e).__name__})',
        )
    return s, start, waves, None


class Spec:
    def __init__(self, folder: Path):
        self.folder = folder
        self.docs = {k: Doc(folder / f"{k}.md") for k in ORDER if (folder / f"{k}.md").is_file()}
        self.bugfix = "bugfix" in self.docs
        self.workflow = self._workflow()
        self.first = (
            "bugfix"
            if self.bugfix or self.workflow == "bugfix"
            else "design"
            if self.workflow == "design-first"
            else "requirements"
        )
        source = self.docs.get("bugfix") or self.docs.get("requirements")
        self.criteria = parse_criteria(source, self.bugfix) if source else []
        self.tasks = parse_tasks(self.docs["tasks"]) if "tasks" in self.docs else []
        design = self.docs.get("design")
        self.cases = parse_cases(design) if design else {}
        self.checks = parse_checks(design) if design else {}
        self.seams = parse_seams(design) if design else {}
        sizes = seam_sizes(design) if design else {}
        self.seam_sizes = sizes
        # End-to-end cases. Like properties, they run only in an optional step.
        self.large_cases = {
            c
            for c, (_, cells) in self.cases.items()
            if cells and any(sizes.get(s) == "large" for s in seams_of(cells[0], self.seams))
        }
        self.properties = parse_properties(design) if design else {}
        self.proof = parse_proof(design) if design else []

    def _workflow(self) -> str:
        for name, key in ((".flow/state.json", "workflow"), (".config.kiro", "workflowType")):
            p = self.folder / name
            if p.is_file():
                try:
                    return json.loads(p.read_text(encoding="utf-8")).get(key) or "requirements-first"
                except ValueError:
                    pass
        return "requirements-first"

    def state_value(self, key: str):
        p = self.folder / ".flow" / "state.json"
        try:
            return json.loads(p.read_text(encoding="utf-8")).get(key) if p.is_file() else None
        except ValueError:
            return None


def task_kind(t: Task) -> str:
    kind = t.fields.get("kind", "").lower()
    return kind if kind in KINDS else "behavior"


def final_task(tasks: list[Task]) -> Task | None:
    """The task that runs the full suite. Only the verify-skill task and the verify-app task can come after it."""
    rest = [t for t in tasks if task_kind(t) not in ("verify-skill", "verify-app")]
    return rest[-1] if rest else None


def selection(spec: Spec) -> dict:
    """The design approach and the folders that the user selected, in a new project or for a restructure."""
    return spec.state_value("restructure") or spec.state_value("project") or {}


def proofs(spec: Spec) -> tuple[set[str], set[str]]:
    """The criteria with a test case that always runs, and the criteria with an app flow."""
    tests = (cells[-1] for c, (_, cells) in spec.cases.items() if c not in spec.large_cases)
    apps = (cells[-1] for _, cells in spec.checks.values())
    return {i for text in tests for i in re.findall(ID, text)}, {i for text in apps for i in re.findall(ID, text)}


def new_folders(spec: Spec) -> list[str]:
    """Each folder of a new file that the selected tree does not have. The gate shows them to the user."""
    doc, tree, found = spec.docs.get("design"), selection(spec).get("tree") or [], []
    if not doc or not tree:
        return []
    for area in (s for s in doc.sections if s.title.strip().lower() in FILE_PARTS):
        lines = code_lines(doc, area)
        signs = any(NEW_FILE.match(line) for _, line in lines)
        found += [not_selected(path, tree) for _, sign, path in tree_paths(lines) if sign == "+" or not signs]
    return list(dict.fromkeys(filter(None, found)))


class Linter:
    """Each finding is an error: the next step cannot read the document. DESIGN.md §9 has the test for a new rule."""

    def __init__(self, spec: Spec):
        self.spec = spec
        self.found: list[Finding] = []

    def add(self, doc: Doc, line: int, rule: str, message: str) -> None:
        self.found.append(Finding(doc.name, max(line, 1), rule, message))

    def run(self, only: str | None = None) -> list[Finding]:
        checks = {"requirements": self.requirements, "bugfix": self.bugfix, "design": self.design, "tasks": self.tasks}
        for kind, doc in self.spec.docs.items():
            if only in (None, kind):
                self.sections(self.form(doc) if kind == "design" else kind, doc)
                checks[kind](doc)
        return sorted(self.found, key=lambda f: (ORDER.index(f.file[:-3]), f.line, f.rule))

    # --- all artifacts
    def form(self, doc: Doc) -> str:
        """The form of design.md. A complete spec has no state, so its headings tell the level."""
        if self.spec.bugfix:
            return "design-bugfix"
        systems = doc.find(r"components and interfaces") and not doc.find(r"flows")
        return "design-high" if self.spec.state_value("design_level") == "high" or systems else "design"

    def sections(self, form: str, doc: Doc) -> None:
        for name, pattern, why in MANDATORY[form]:
            s = doc.find(pattern)
            if not s:
                self.add(doc, 1, "SECTION_MISSING", f'no "{name}" section. {why}')
            elif not doc.body(s).strip():
                self.add(doc, s.line, "SECTION_EMPTY", f'the "{name}" section has no content. {why}')

    def cases_in(self, s: Section) -> list[str]:
        """The test cases and the app flows of a section."""
        found = {**self.spec.cases, **self.spec.checks}
        return [c for c, (line, _) in found.items() if s.line < line <= s.end]

    # --- requirements and bugfix
    def ids(self, doc: Doc) -> None:
        seen: dict[str, int] = {}
        for c in self.spec.criteria:
            if c.id in seen:
                message = f"criterion {c.id} is already on line {seen[c.id]}. Give it a new number."
                self.add(doc, c.line, "CRIT_ID", message)
            seen.setdefault(c.id, c.line)

    def requirements(self, doc: Doc) -> None:
        self.ids(doc)
        items = success_criteria(doc)
        for label, what in (
            ("Flow", "a main flow that must work"),
            ("Typical input", "an input that people really use"),
        ):
            if not any(i.startswith(label) for i in items):
                self.add(
                    doc,
                    1,
                    "REQ_READY",
                    f'"### Success Criteria" has no "- **{label}:** …" item. Name {what}. The review uses this list as its quality bar.',
                )
        scope = doc.find(r"out of scope", (2,))
        if not scope or not doc.body(scope).strip():
            self.add(
                doc,
                scope.line if scope else 1,
                "REQ_READY",
                'no "## Out of Scope" section with text. List what the user decided not to build, or write "Nothing". The review uses it to select fix now or later.',
            )
        area = doc.find(r"requirements", (2,))
        heads = [s for s in doc.children(area) if s.level == 3] if area else []
        if area and not heads:
            self.add(doc, area.line, "REQ_HEADING", 'no "### Requirement N: Title" heading.')
        for number, s in enumerate(heads, 1):
            m = re.fullmatch(r"Requirement (\d+): \S.*", s.title)
            if not m or int(m.group(1)) != number:
                message = f'"{s.title}" is not correct. Use "### Requirement {number}: Title".'
                self.add(doc, s.line, "REQ_HEADING", message)
            num = m.group(1) if m else str(number)
            own = [c for c in self.spec.criteria if s.line < c.line <= s.end]
            if not own:
                self.add(doc, s.line, "CRIT_NONE", f"requirement {num} has no acceptance criterion.")
            for k, c in enumerate(own, 1):
                if c.id != f"{num}.{k}":
                    self.add(doc, c.line, "CRIT_ID", f"criterion {c.id} must be {num}.{k}.")
        for c in self.spec.criteria:
            if not re.match(r"(WHEN|WHILE|IF|WHERE|THE)\b", c.text) or not re.search(r"\bSHALL\b", c.text):
                self.add(
                    doc,
                    c.line,
                    "CRIT_EARS",
                    f"criterion {c.id} is not in EARS form. Start with WHEN, WHILE, IF, WHERE or THE, and use SHALL.",
                )

    def bugfix(self, doc: Doc) -> None:
        self.ids(doc)
        intro = doc.find(r"introduction")
        steps = r"(\*\*|### )Reproduction( Steps)?:?(\*\*)?:?.*\n+\s*1[.)]\s+\S"
        if intro and not re.search(steps, doc.body(intro), re.IGNORECASE):
            message = 'no numbered list below "### Reproduction Steps" in the Introduction.'
            self.add(doc, intro.line, "BUG_REPRO", message)
        forms = {
            "current": (
                "1",
                lambda t: re.match(r"(WHEN|WHILE|IF)\b", t) and "THEN" in t and "SHALL" not in t,
                "WHEN … THEN the system <wrong behavior>, with no SHALL",
            ),
            "expected": (
                "2",
                lambda t: re.match(r"(WHEN|WHILE|IF|THE)\b", t) and re.search(r"\bSHALL\b(?! CONTINUE TO)", t),
                "WHEN … THEN the system SHALL <correct behavior>",
            ),
            "unchanged": (
                "3",
                lambda t: "SHALL CONTINUE TO" in t,
                "WHEN … THEN the system SHALL CONTINUE TO <behavior>",
            ),
        }
        for group, (prefix, ok, form) in forms.items():
            own = [c for c in self.spec.criteria if c.group == group]
            section = doc.find(rf"{group} behavior")
            if section and not own:
                self.add(doc, section.line, "CRIT_NONE", f"the {group} behavior has no criterion {prefix}.1.")
            for k, c in enumerate(own, 1):
                if c.id != f"{prefix}.{k}":
                    self.add(doc, c.line, "CRIT_ID", f"criterion {c.id} must be {prefix}.{k}.")
                if not ok(c.text):
                    self.add(doc, c.line, "BUG_FORM", f"criterion {c.id} must have the form: {form}.")

    # --- design
    def design(self, doc: Doc) -> None:
        spec, form = self.spec, self.form(doc)
        known = {c.id for c in spec.criteria}
        testing = doc.find(r"testing strategy", (2,))
        tested = next((s for part in flows(doc).values() if (s := flow_part(doc, part, "Test Cases"))), testing)
        at = tested.line if tested else 1
        if tested and not spec.cases and not spec.checks:
            message = 'the design has no test case. Add "- **TC-1**: <scenario> → <expected> (1.1)".'
            self.add(doc, at, "CASE_NONE", message)
        if form == "design":
            self.flows(doc)
        self.cases(doc, known)
        self.app_checks(doc, at, known)
        self.design_approach(doc)
        for pid, (s, ids) in spec.properties.items():
            unknown = [i for i in ids if i not in known] if known else []
            if not ids and known:
                self.add(doc, s.line, "PROP_FORM", f'{pid} has no "**Validates: Requirements X.Y**" line.')
            elif unknown:
                self.add(doc, s.line, "PROP_FORM", f"{pid} validates {', '.join(unknown)}, which do not exist.")
        self.proved(doc, at)
        self.safety_fact(doc, form == "design")

    def cases(self, doc: Doc, known: set[str]) -> None:
        spec = self.spec
        where = "through `Library` (small):" if flows(doc) else "(S1)"
        for case, (line, cells) in spec.cases.items():
            if len(cells) != 4 or not all(cells):
                self.add(
                    doc,
                    line,
                    "CASE_FIELD",
                    f'{case} is not complete. Write "- **{case}**: <scenario> → <expected> (<criteria>)", below a line that names the seam, such as {where}.',
                )
                continue
            seam, _, _, crits = cells
            if not seams_of(seam, spec.seams):
                message = f'{case} names the seam "{seam}", which the design does not define.'
                self.add(doc, line, "CASE_REF", message)
            ids = re.findall(ID, crits)
            unknown = [i for i in ids if i not in known]
            if known and (unknown or not ids and case not in spec.proof):
                message = f"{case} covers {', '.join(unknown) or 'no criterion'}. Name criteria that exist."
                self.add(doc, line, "CASE_REF", message)

    def proved(self, doc: Doc, at: int) -> None:
        """Each criterion has a proof that always runs: a test case at a small or medium seam, or an app flow."""
        spec = self.spec
        if not spec.cases and not spec.checks:
            return  # CASE_NONE reports it
        optional = {i for _, ids in spec.properties.values() for i in ids}
        optional |= {i for c in spec.large_cases for i in re.findall(ID, spec.cases[c][1][-1])}
        by_test, by_app = proofs(spec)
        for c in spec.criteria:
            if c.id in by_test | by_app:
                continue
            message = (
                f"only a property or an end-to-end case covers criterion {c.id}. Those steps are optional, so add a test case at a small or medium seam, or an app flow."
                if c.id in optional
                else f"no test case and no app flow covers criterion {c.id}."
            )
            self.add(doc, at, "CRIT_UNTESTED", message)

    def safety_fact(self, doc: Doc, needed: bool) -> None:
        """One Blast Radius has the fact that makes the change safe, with the test case that proves it."""
        blasts = blast_parts(doc)
        message = (
            'the Blast Radius needs "**Safety fact:** <one fact>" and "**Proof:** TC-n", where TC-n is a test case.'
        )
        fact = lambda s: bool(re.search(r"\*\*Safety fact:?\*\*:?\s*\S", doc.body(s), re.IGNORECASE))
        proof = lambda s: bool(re.search(r"\*\*Proof:?\*\*:?\s*.*TC-\d", doc.body(s)))
        if needed and not blasts:
            self.add(doc, 1, "BLAST_FACT", f"no Blast Radius. One flow has it, and {message[0].lower()}{message[1:]}")
        for blast in blasts:
            alone = not any(map(fact, blasts)) and blast is blasts[0]  # one flow has the fact of the change
            if alone or fact(blast) != proof(blast) or any(p not in self.spec.cases for p in self.spec.proof):
                self.add(doc, blast.line, "BLAST_FACT", message)

    def design_approach(self, doc: Doc) -> None:
        """The design names the design approach that the user selected, in a new project or for a restructure."""
        chosen = {} if self.spec.bugfix else selection(self.spec).get("approaches") or {}
        s = doc.find(r"design approach", (3,))
        for app, name in chosen.items():
            lines = [a[0].replace("**", "").lower() for a in approach_apps(doc)]
            line = next((l for l in lines if l.startswith(f"{app.lower()}:")), "")
            if any(part.strip().lower() not in line for part in name.split("+")):
                message = (
                    f'"### Design Approach" does not name the choice of the user. Write "**{app_title(app)}:** {name}".'
                )
                self.add(doc, s.line if s else 1, "DESIGN_APPROACH", message)

    def flows(self, doc: Doc) -> None:
        """Each row of Flows has a part with its files, its call tree, its pseudocode and its test cases."""
        table, named = doc.find(r"flows"), flows(doc)
        if not table:
            return  # SECTION_MISSING reports it
        rows = parse_table(doc, table, *FLOW_COLUMNS) or []
        if not rows:
            message = 'Flows has no row. Add "| Flow | Trigger | Data in | Data out |", with one row for each flow.'
            self.add(doc, table.line, "FLOW_MISSING", message)
        for n, row in rows:
            name = row["flow"].strip("*` ")
            part = named.get(name.lower())
            if not part:
                self.add(doc, n, "FLOW_MISSING", f'the flow "{name}" has no part. Add "## {name}".')
                continue
            for want in [p for p in FLOW_PARTS if p not in FLOW_OPTIONAL]:
                s, tested = flow_part(doc, part, want), want == "Test Cases"
                functions = want == "Implementation" and flow_functions(doc, part)  # a signature can be sufficient
                if not s or not (self.cases_in(s) if tested else functions or code_lines(doc, s)):
                    what = f"has no {'test case' if tested else 'code block'}" if s else "is not there"
                    self.add(doc, (s or part).line, "FLOW_MISSING", f'{name}: "### {want}" {what}.')

    def app_checks(self, doc: Doc, at: int, known: set[str]) -> None:
        """The cases that spec-e2e does in the running app. Each app has one, or a reason why it needs none."""
        spec = self.spec
        skills = spec.state_value("verify_skills")  # None: a complete spec has no state
        names = [Path(s).parent.name for s in skills or []]
        if names and not spec.checks:
            self.add(
                doc,
                at,
                "VERIFY_MISSING",
                f'the repository has {", ".join(names)}, and the design has no case for the running app. Add "{VERIFY_GROUP}" with "- **V1**: <user flow> → <what the user sees> (1.1)".',
            )
        text = "\n".join(
            line for _, line in doc.prose()
        )  # a V case names its skill, and a sentence gives the reason for no case
        for name in names if spec.checks else ():
            if not re.search(rf"{re.escape(name)}(?![\w-])", text):
                self.add(
                    doc,
                    at,
                    "VERIFY_MISSING",
                    f"no app flow uses {name}. Add one, or write one sentence that names {name} and says why the change cannot affect that app.",
                )
        for case, (line, (skill, flow, expected, crits)) in spec.checks.items():
            ids = re.findall(ID, crits)
            unknown = [i for i in ids if i not in known]
            if not flow or not expected:
                message = (
                    f'{case} is not complete. Write "- **{case}**: <user flow> → <what the user sees> (<criteria>)".'
                )
            elif known and (unknown or not ids):
                message = f"{case} covers {', '.join(unknown) or 'no criterion'}. Name criteria that exist."
            elif not skill or skills is not None and skill not in names:
                message = f"{case} uses {skill or 'no skill'}. Name a skill of the repository in the line above the list: {', '.join(names) or 'there is none'}."
            else:
                continue
            self.add(doc, line, "VERIFY_CASE", message)

    # --- tasks
    def tasks(self, doc: Doc) -> None:
        spec, tasks = self.spec, self.spec.tasks
        area = doc.find(r"tasks|implementation tasks", (2,))
        at = area.line if area else 1
        if not tasks:
            self.add(doc, at, "TASK_FORMAT", 'no task. Use "### 1. <behavior>".')
        self.task_numbers(doc, tasks)
        _, json_line, data, json_error = graph_json(doc)
        details = data.get("details") if isinstance(data, dict) else None
        details = details if isinstance(details, dict) else {}
        allowed = {"kind", "design", "files", "tests", "verify", "start", "checks"}  # the waves give the order
        for tid, info in details.items():
            if tid not in {t.id for t in tasks}:
                self.add(doc, json_line, "TASK_REF", f'"details" has task {tid}, which tasks.md does not have.')
            if extra := sorted(set(info) - allowed) if isinstance(info, dict) else []:
                message = f"the details of task {tid} have unknown keys: {', '.join(extra)}. The keys are {', '.join(sorted(allowed))}."
                self.add(doc, json_line, "TASK_FIELD", message)
        known, covered = {c.id for c in spec.criteria}, set()
        starters = [t for t in tasks if t.start]
        for t in starters[1:]:
            message = f"task {t.id} has a start command, and task {starters[0].id} has one too. Use one command for all services."
            self.add(doc, t.line, "TASK_FIELD", message)
        for t in tasks:
            kind = task_kind(t)
            self.task_steps(doc, t, kind)
            self.task_fields(doc, t, kind)
            if re.search(r"\ball\b", t.fields.get("requirements", "") + t.fields.get("bugfix", ""), re.IGNORECASE):
                message = f'task {t.id} cites "All". Name each criterion, so that a gap is visible.'
                self.add(doc, t.line, "REQ_ALL", message)
            unknown = [i for i in t.requirements if i not in known]
            if unknown and known:
                message = f"task {t.id} cites criteria that do not exist: {', '.join(dict.fromkeys(unknown))}."
                self.add(doc, t.line, "TASK_REF", message)
            # a setup task has no behavior, the e2e steps are optional, and the last two have no code
            if kind not in ("setup", "e2e", "verify-skill", "verify-app"):
                covered |= set(t.requirements)
            if kind == "behavior" and not t.tests and not json_error:
                self.add(
                    doc,
                    t.line,
                    "TEST_SLICE",
                    f'task {t.id} needs a red result, and its details name no test file. Add "tests": ["<path>"]. Use the kind guard for a test that passes before the change.',
                )
            if t.start and kind != "setup":
                message = f"task {t.id} has a start command, but it is a {kind} task. Only the setup task that makes the service gives it."
                self.add(doc, t.line, "TASK_FIELD", message)
        for c in spec.criteria if tasks else ():
            if c.id not in covered:
                self.add(doc, at, "CRIT_UNCOVERED", f"no task covers criterion {c.id}.")
        self.graph(doc, tasks)
        if json_error and any(t.heading for t in tasks):
            return  # GRAPH_JSON reports the cause. The other checks need the details.
        last = final_task(tasks)
        self.design_links(doc, tasks, at)
        self.verify_task(doc, tasks, last)
        if last:
            self.last_task(doc, tasks, last, details)

    def task_numbers(self, doc: Doc, tasks: list[Task]) -> None:
        for n, line in doc.prose():
            heading = re.match(r"### (Task )?\d+ ", line)
            step = r"\s*- \[.\]\*? \d+"
            if heading or re.match(rf"{step}(\.\d+)?\*? [^.]", line) and not re.match(rf"{step}(\.\d+\*?|\.)\s", line):
                form = "### 1. <behavior>" if heading else "- [ ] 1. <behavior>"
                message = f'"{line.strip()[:50]}" has no period after the number. Use "{form}".'
                self.add(doc, n, "TASK_FORMAT", message)
        numbers: dict[str, int] = {}
        for t in tasks:
            if t.id in numbers:
                self.add(doc, t.line, "TASK_FORMAT", f"task {t.id} is already on line {numbers[t.id]}.")
            numbers.setdefault(t.id, t.line)

    def task_steps(self, doc: Doc, t: Task, kind: str) -> None:
        spec, steps = self.spec, {sid: title for sid, title, _ in t.subtasks}
        if t.heading and not steps:
            message = f'task {t.id} has no checkbox. Add its steps: "- [ ] {t.id}.1 Write failing tests (TC-1)".'
            self.add(doc, t.line, "TASK_FORMAT", message)
        may_skip = lambda i: i.startswith("P") or i in spec.large_cases
        wrong = [
            sid
            for sid in t.optional_steps
            if not (ids := re.findall(r"\b(?:TC-\d+|P\d+)\b", steps[sid])) or not all(map(may_skip, ids))
        ]
        if t.optional or wrong:
            message = f'{"task " + t.id if t.optional else "step " + wrong[0]} is optional. Only a step of property tests or end-to-end tests can be optional: "- [ ] {t.id}.3* Write property tests (P1)".'
            self.add(doc, t.line, "TASK_FORMAT", message)
        early = [i for i in re.findall(r"\bV\d+\b", " ".join(steps.values())) if i in spec.checks]
        if early and kind != "verify-app":
            message = f"task {t.id} names {', '.join(early)}. Put the cases of {VERIFY_GROUP} in the verify-app task after the final task."
            self.add(doc, t.line, "TASK_FORMAT", message)
        for sid, title, n in t.subtasks:
            large = [i for i in re.findall(r"\bTC-\d+\b", title) if i in spec.large_cases]
            if large and kind != "e2e":
                message = f"step {sid} names {', '.join(large)}, which use a large seam. Put end-to-end cases in the e2e task before the final task."
                self.add(doc, n, "TASK_FORMAT", message)
            elif kind == "e2e" and sid not in t.optional_steps:
                message = f'step {sid} of the e2e task is required. End-to-end tests are optional: "- [ ] {sid}* Write end-to-end tests (TC-9)".'
                self.add(doc, n, "TASK_FORMAT", message)

    def task_fields(self, doc: Doc, t: Task, kind: str) -> None:
        if t.heading and graph_json(doc)[3]:
            return  # GRAPH_JSON reports the cause
        need = {
            "final": ["verify"],
            "setup": ["files", "verify"],
            "verify-skill": ["files"],
            "verify-app": ["requirements"],
        }.get(kind, ["requirements", "files", "verify"])
        cases = lambda text: ", ".join(dict.fromkeys(re.findall(r"\b(?:TC-\d+|P\d+)\b", text)))
        design = t.fields.get("design", "")
        problem = ""
        if kind == "verify-skill" and t.verify:
            problem = "it has a verify command. spec.py lints the skill. Remove the command"
        elif kind == "verify-app":
            outside = [f for f in t.files if not re.search(r"(^|/)verify-[^/]+/features/", f)]
            tests = cases(" ".join(title for _, title, _ in t.subtasks))
            if t.verify:
                problem = "it has a verify command. spec-e2e drives the app, and spec.py checks its report. Remove the command"
            elif tests:
                problem = f"it names {tests}. Those cases are tests. Name the cases of {VERIFY_GROUP}, such as V1"
            elif not re.search(r"\bV\d+\b", design):
                problem = f"it names no case of {VERIFY_GROUP}. Name each one in its step, such as (V1)"
            elif outside:
                problem = f"it declares {', '.join(outside)}. It can change only feature files of the verify skill"
        elif kind == "setup" and (tests := cases(f"{t.text} {design}")):
            problem = f"it names {tests}. A test case belongs in a behavior or guard task"
        if problem:
            self.add(doc, t.line, "TASK_FIELD", f"task {t.id} is a {kind} task, but {problem}.")
        have = dict(t.fields, requirements=t.fields.get("requirements") or t.fields.get("bugfix", ""))
        missing = [] if t.acceptance else ["Acceptance"]
        missing += [f"_{k.capitalize()}_" for k in need if not have.get(k, "").strip()]
        if missing:
            self.add(doc, t.line, "TASK_FIELD", f"task {t.id} does not have: {', '.join(missing)}.")
        given = t.fields.get("kind", "")
        if given and given.lower() not in KINDS:
            message = f'task {t.id}: kind "{given}" is not {", ".join(KINDS[:-1])} or {KINDS[-1]}.'
            self.add(doc, t.line, "TASK_FIELD", message)

    def last_task(self, doc: Doc, tasks: list[Task], last: Task, details: dict) -> None:
        """The final task runs each full suite, the proof of the safety fact and the recorded checks."""
        if task_kind(last) != "final":
            message = f"the last task ({last.id}) must have the kind final. It runs the full test suite and the blast-radius checks."
            self.add(doc, last.line, "LAST_TASK", message)
            return
        self.check_commands(doc, tasks, last, details)
        absent = [f for f in self.spec.state_value("test_commands") or [] if f not in last.verify]
        if absent:
            message = f"task {last.id} must verify with each full test command: {', '.join(f'`{f}`' for f in absent)}."
            self.add(doc, last.line, "LAST_TASK", message)
        proof = self.spec.proof
        if proof and not set(proof) & set(re.findall(r"TC-\d+", last.fields.get("design", ""))):
            message = f"task {last.id} must name the blast-radius proof in _Design_: {', '.join(proof)}."
            self.add(doc, last.line, "LAST_TASK", message)

    def check_commands(self, doc: Doc, tasks: list[Task], last: Task, details: dict) -> None:
        """The final task runs the lint, format and type checks of the project one time."""
        for t in tasks:
            info = details.get(t.id)
            given = info.get("checks") if isinstance(info, dict) else None
            if given is None:
                continue
            problem = check_form(given) if t is last else 'only the final task has "checks"'
            if problem:
                self.add(doc, t.line, "CHECKS", f"task {t.id}: {problem}.")
                return
        wanted = (self.spec.state_value("checks") or {}).get("want", [])
        absent = [k for k in wanted if k not in last.checks]
        if absent:
            message = f'the "checks" of the final task ({last.id}) have no {" and no ".join(absent)} command. The project has these tools, or this plan adds them.'
            self.add(doc, last.line, "CHECKS", message)

    def verify_task(self, doc: Doc, tasks: list[Task], last: Task | None) -> None:
        """One verify-app task comes directly after the final task, in the last wave. In a new project, the task that
        creates the verify skill comes between them."""
        spec = self.spec
        self.skill_task(doc, tasks, last)
        own = [t for t in tasks if task_kind(t) == "verify-app"]
        if not own:
            if last and (spec.checks or spec.state_value("verify_skills")):
                message = f"no task drives the running app. Add a task with the kind verify-app after task {last.id}, for the cases of {VERIFY_GROUP}."
                self.add(doc, last.line, "VERIFY_MISSING", message)
            return
        t, waves = own[0], [ids for _, ids in parse_graph(doc)[2] or []]
        if len(own) > 1 or t is not tasks[-1] or waves and waves[-1] != [t.id]:
            message = f"task {t.id} is a verify-app task. Write one such task, directly after the final task and alone in the last wave."
            self.add(doc, t.line, "LAST_TASK", message)

    def skill_task(self, doc: Doc, tasks: list[Task], last: Task | None) -> None:
        folder = (self.spec.state_value("project") or {}).get("verify")
        own = [t for t in tasks if task_kind(t) == "verify-skill"]
        if folder and not own and last:
            message = f"the user wants {folder}, and no task creates it. Add a task with the kind verify-skill after task {last.id}."
            self.add(doc, last.line, "VERIFY_MISSING", message)
        if not own:
            return
        t, waves = own[0], [ids for _, ids in parse_graph(doc)[2] or []]
        if len(own) > 1 or len(tasks) < 3 or tasks[-2] is not t or waves and waves[-2:-1] != [[t.id]]:
            message = f"task {t.id} is a verify-skill task. Write one such task, between the final task and the verify-app task, and alone in its wave."
            self.add(doc, t.line, "LAST_TASK", message)
        elif self.spec.state_value("workflow") and not folder:
            message = f"task {t.id} creates a verify skill, but the user did not ask for one. Remove the task."
            self.add(doc, t.line, "TASK_FIELD", message)
        elif folder and any(not f.startswith(f"{folder}/") for f in t.files):
            self.add(doc, t.line, "TASK_FIELD", f"task {t.id} must name only files in {folder}/.")

    def design_links(self, doc: Doc, tasks: list[Task], at: int) -> None:
        spec = self.spec
        design = spec.docs.get("design")
        if not design or not tasks:
            return
        used: set[str] = set()
        drives_app = any(task_kind(t) == "verify-app" for t in tasks)  # with no such task, VERIFY_MISSING reports it
        for t in tasks:
            check = r"|V\d+" if task_kind(t) == "verify-app" else ""
            for ref in filter(None, (r.strip(" `") for r in re.split(r"[;,]", t.fields.get("design", "")))):
                if re.fullmatch(rf"TC-\d+|P\d+|S\d+{check}", ref):
                    used.add(ref)
                    if any(ref in x for x in (spec.cases, spec.properties, spec.seams, spec.checks)):
                        continue
                    message = f"task {t.id} names {ref}, which design.md does not have."
                elif flows(design) and ref.lower() in {p.lower() for p in FLOW_PARTS[:-1]}:
                    message = f'task {t.id} names "{ref}", and each flow has that part. Name the flow or the function.'
                elif not match_sections(design, ref):
                    message = f'task {t.id} names the design part "{ref}", which is not a heading in design.md.'
                else:
                    continue
                self.add(doc, t.line, "TASK_REF", message)
            used |= {f"P{n}" for n in re.findall(r"\bProperty (\d+)", t.text)}
        for what, ids in (
            ("no task implements the test case", spec.cases),
            ("the verify-app task does not name the case", spec.checks if drives_app else ()),
            ("no task implements the property", spec.properties),
        ):
            for i in ids:
                if i not in used:
                    self.add(doc, at, "CASE_UNUSED", f"{what} {i}.")
        last = final_task(tasks)
        proved = (set(re.findall(r"TC-\d+", t.fields.get("design", ""))) for t in tasks if t is not last)
        if design.find(r"blast radius") and not any(set(spec.proof) & ids for ids in proved):
            message = "no task before the last one implements the blast-radius proof. Add a task that proves the safety fact with code that runs."
            self.add(doc, at, "FACT_TASK", message)

    def graph(self, doc: Doc, tasks: list[Task]) -> None:
        s, start, waves, error = parse_graph(doc)
        if not s:
            self.add(doc, 1, "GRAPH_MISSING", 'no "Task Dependency Graph" section. The waves need it.')
            return
        if waves is None:
            self.add(doc, start, "GRAPH_JSON", f"the Task Dependency Graph {error}.")
            return
        valid = {t.id for t in tasks} | {sid for t in tasks for sid, _, _ in t.subtasks}
        by_id = {t.id: t for t in tasks}
        wave_of: dict[str, int] = {}
        for index, (wid, entries) in enumerate(waves):
            lines = range(start, s.end + 1)
            line = next((n for n in lines if re.search(rf'"id"\s*:\s*{wid}\b', doc.lines[n - 1])), start)
            for e in entries:
                quoted = json.dumps(e, ensure_ascii=False)
                at = next((n for n in range(line, s.end + 1) if quoted in doc.lines[n - 1]), line)
                short = e if len(e) <= 24 else e[:20].rstrip() + "…"
                if e in valid:
                    top = e.split(".")[0]
                    if top != e and by_id[top].fields.get("verify"):
                        message = f'wave {wid} entry "{e}" is a subtask. One run does the full slice. Use "{top}".'
                        self.add(doc, at, "GRAPH_ID", message)
                    if e in wave_of:
                        self.add(doc, at, "GRAPH_COVER", f"task {e} is in two waves.")
                    wave_of[e] = index
                    continue
                m = re.match(r"(\d+(?:\.\d+)?)", e)
                near = m.group(1) if m and m.group(1) in valid else ""
                if near:
                    wave_of[near] = index
                message = f'is not a task ID. Use "{near}"' if near else "is not a task in this file"
                self.add(doc, at, "GRAPH_ID", f'wave {wid} entry "{short}" {message}.')
        for t in tasks:
            subs = [sid for sid, _, _ in t.subtasks]
            absent = [x for x in subs if x not in wave_of]
            if t.id not in wave_of and (not subs or absent):
                what = f"task {t.id}" if len(absent) == len(subs) else ", ".join(absent)
                self.add(doc, t.line, "GRAPH_COVER", f"no wave has {what}.")
        for wid, entries in waves:
            group = [by_id[e] for e in dict.fromkeys(e.split(".")[0] for e in entries if e in valid)]
            for i, a in enumerate(group):
                for b in group[i + 1 :]:
                    if same := sorted(set(a.files) & set(b.files)):
                        message = f"tasks {a.id} and {b.id} are both in wave {wid} and edit {', '.join(same)}. Move one to a later wave."
                        self.add(doc, b.line, "WAVE_FILE", message)


def match_sections(doc: Doc, ref: str) -> list[Section]:
    """The headings that a _Design_ reference names. Backticks and case do not matter. Two flows can each have
    a Blast Radius: then the reference names the two."""
    want = ref.replace("`", "").strip().lower()
    heads = [(s, s.title.replace("`", "").strip().lower()) for s in doc.sections if s.level > 1]
    return [s for s, t in heads if t == want] or ([s for s, t in heads if want in t][:1] if len(want) > 2 else [])


def lint(folder: Path, only: str | None = None) -> list[Finding]:
    return Linter(Spec(folder)).run(only)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Lint the artifacts of one spec.")
    p.add_argument("spec_dir", type=Path)
    p.add_argument("--only", choices=ORDER, help="report on one artifact")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    folder = a.spec_dir
    only = a.only
    if folder.is_file():
        only, folder = folder.stem, folder.parent
    if not any((folder / f"{k}.md").is_file() for k in ORDER):
        print(f"{folder} has no requirements.md, bugfix.md, design.md or tasks.md.", file=sys.stderr)
        return 2
    found = lint(folder, only)
    if a.json:
        print(json.dumps([asdict(f) for f in found], indent=1, ensure_ascii=False))
    else:
        for f in found:
            print(f)
    print(f"errors={len(found)}", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    with contextlib.suppress(AttributeError, ValueError):  # "| head" must not cause a traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())

#!/usr/bin/env python3
"""Lint the artifacts of one spec. Standard library only.

Usage: spec_lint.py SPEC_DIR [--only requirements|bugfix|design|tasks] [--json]
Output: file:line severity RULE message
Exit code: 0 no error, 1 one or more errors, 2 wrong usage.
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

# The most words for one item. The numbers come from the reference specs, with some space for exact values.
LIMIT = {
    "introduction": 70,
    "paragraph": 55,
    "list item": 30,
    "table cell": 20,
    "criterion": 35,
    "requirement title": 8,
    "glossary term": 25,
    "task title": 8,
    "acceptance point": 20,
    "subtask": 15,
    "code comment": 15,
}

# artifact -> [(name, title pattern, reason)]
MANDATORY = {
    "requirements": [
        ("Introduction", r"introduction", "It holds the confirmed intent."),
        ("Glossary", r"glossary", "It gives one word to one thing."),
        ("Requirements", r"requirements", "It holds the criteria that all later artifacts cite."),
    ],
    "bugfix": [
        ("Introduction", r"introduction", "It holds the symptom, the intent and the reproduction steps."),
        ("Current Behavior", r"current behavior", "It states the defect that a test must reproduce."),
        ("Expected Behavior", r"expected behavior", "It states what the fix must do."),
        ("Unchanged Behavior", r"unchanged behavior", "It sets the limit of the fix."),
    ],
    "design": [
        ("Overview", r"overview", "It states the solution in a few lines."),
        ("Architecture", r"architecture", "It shows where the change is."),
        ("Alternatives Considered", r"alternatives considered", "It records the rejected shape and the reason."),
        (
            "Components and Interfaces",
            r"components and interfaces",
            "It holds the signatures that the tasks implement.",
        ),
        ("Data Models", r"data models?", "It names the owner of each piece of state."),
        ("Error Handling", r"error handling", "It states the response to each failure."),
        ("Blast Radius", r"blast radius", "It names what the change can break and why it is safe."),
        ("Testing Strategy", r"testing strategy", "It holds the seams, and the tests that no flow owns."),
        (
            "Correctness Properties",
            r"correctness properties",
            "It holds the universal rules, or the reason why there is none.",
        ),
    ],
    "design-bugfix": [
        ("Bug Details", r"bug details", "It locates the defect."),
        ("Root Cause", r"(hypothesized )?root cause", "The fix must remove the cause, not the symptom."),
        ("Fix Implementation", r"fix implementation", "It states the smallest change that removes the cause."),
    ],
    "design-first": [
        ("Introduction", r"introduction", "The design is the first artifact, so it holds the confirmed intent."),
    ],
    "tasks": [
        ("Overview", r"overview", "It states the order of the slices and the reason."),
        ("Tasks", r"tasks", "It holds the slices."),
    ],
}
# A bugfix design has none of these. A small fix changes no signature and no data.
KINDS = ("behavior", "guard", "setup", "e2e", "final", "verify-skill", "verify-app")
E2E_GROUP = "End-to-End Tests"
VERIFY_GROUP = "App Verification"  # the V cases that spec-e2e does in the running app
VERIFY_SKILL = re.compile(r"\bverify-[a-z0-9][a-z0-9-]*")
# A task that names one of these parts gets each test case of the spec in its extract.
WIDE_PARTS = {
    "testing strategy",
    "test cases",
    "unit tests",
    "integration tests",
    "edge cases",
    "user interface tests",
    "exploration tests",
    "preservation tests",
    "correctness properties",
}
# At level low, each other part of the design is code. These parts are prose, tables or test cases.
NOT_CODE = re.compile(
    r"(introduction|overview|glossary|key (design )?decisions|architecture|file changes|folder structure|systems touched|alternatives considered|bug details|"
    r"(hypothesized )?root cause|error handling|migration and compatibility|testing strategy|blast radius|correctness properties)(\s*\(.*\))?",
    re.IGNORECASE,
)
PROSE = (45, 80)  # the most words of prose in a part with no code, and in a part with code
UI_ERRORS, UI_TESTS = (
    "User Interface Errors",
    "User Interface Tests",
)  # at level low, each flow has the two in its own parts
UI_PARTS = ("User Flow", "Component Tree", "State")  # of a design of systems
LOOK = re.compile(r"\b(look|design system|visual|theme|palette|colou?rs?|style)\b", re.IGNORECASE)
UNSET = re.compile(r"<(?:hex|px|value)>")  # a value of the Theme that templates/user-interface.md leaves open
# The parts of each flow, from high to low. The optional ones are for a flow with a screen, and a change that other code reads.
FLOW_PARTS = ("User Interface", "Files", "Call Tree", "Implementation", "Test Cases", "Blast Radius")
FLOW_OPTIONAL = ("User Interface", "Blast Radius")
# The "##" parts that a design with flows does not have, and the place of their content.
IN_FLOWS = {
    "components and interfaces": "the Implementation of its flow",
    "error handling": "the code, the status table or the User Interface of its flow",
    "testing strategy": "Test Cases and Blast Radius of its flow",
    "user interface": "the User Interface and the Call Tree of its flow",
}
SEAM_LINE = re.compile(r"\bthrough (.+?)(?: \((small|medium|large)\))?:?\s*$", re.IGNORECASE)  # above a list of cases
FAILURE = re.compile(
    r"\b(refus\w*|reject\w*|error|fail\w*|invalid|not valid|wrong|gone|ended|expired|denied|not? (answer|connection|permission)|does not (load|answer))\b",
    re.IGNORECASE,
)
EVENT = re.compile(r"[+-]?[\s│├└─|`-]*on\w*\(")  # "on(press)" in a call tree, or "onPressed()"
FILE_PARTS = {"files", "project files", "design approach"}  # the parts with a file tree
FLOW_NUMBER = re.compile(r"flow\b|F\d+\b", re.IGNORECASE)  # a name such as "Flow F1: Renew a loan"
FLOW_LINK = re.compile(r"\s(?:#|//)\s*→\s*([^()]+?)\s*(?:\([\d., ]+\))?\s*$")  # "# → Renew a loan"
COMMENT = re.compile(r"(?:^|\s)(?:#|//)\s*(.*?)\s*$")
CRIT_SUFFIX = re.compile(r"\((\d+\.\d+(?:,\s*\d+\.\d+)*)\)$")  # "(1.1, 2.1)" at the end of a comment
ROUTE_PATH = re.compile(r"(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS|WS)\s+(\S+)")
CHANGED_FILE = re.compile(r"(?!---\s|\+\+\+\s)[+!-].*\w")  # a line of a file tree
TREE_LINE = re.compile(r"([+!-]?)([\s│├└─|`-]*)(\S.*)")  # the sign, the branches and the name of a file or a folder
# How an error of the interface reaches the user. templates/user-interface.md tells when to use each one.
ERROR_FORM = re.compile(
    r"\b(inline|banner|toast|snackbar|dialog|sheet|error view|notification|status line)\b", re.IGNORECASE
)
FIX_FILE = re.compile(r"\s*(?:\+\+\+|---) \S*\w")  # the line of a diff that names its file
COMPONENT = re.compile(r"[+-]?\s*(?:<[\w.]+|[A-Z]\w*)")  # the first line of a behavior: <UploadButton>, or UploadButton
VIEW_FILE = re.compile(r"[\w./\[\]()@-]+\.(?:tsx|jsx|vue|svelte|astro|xaml|axaml|storyboard|xib|qml|razor|cshtml)\b")
NOT_IN_BUGFIX = {"Architecture", "Components and Interfaces", "Data Models", "Error Handling"}
OPTIONAL = {
    "bugfix": [("Glossary", r"glossary", "the bug uses terms of the domain")],
    "design": [
        ("Key Decisions", r"key (design )?decisions", "you made more than one real choice"),
        (
            "Migration and Compatibility",
            r"migration and compatibility",
            "the change alters a public interface or stored data",
        ),
        ("Glossary", r"glossary", "the design uses terms that the requirements do not define"),
    ],
    "tasks": [("Notes", r"notes", "one constraint applies to many tasks")],
}

VAGUE = re.compile(
    r"\b(fast|quick(ly)?|slow|easy|easily|simple|simply|user[- ]friendly|intuitive|appropriate(ly)?|proper(ly)?|"
    r"reasonabl[ey]|robust|seamless(ly)?|efficient(ly)?|gracefully|as needed|if necessary|etc\.?|and so on)\b",
    re.IGNORECASE,
)
VAGUE_RESULT = re.compile(
    r"^(it |the )?(result )?(is |are )?(works?|correct(ly)?|right|ok|okay|success(ful)?|pass(es)?|as expected|valid|proper)( (correctly|result|output|value|as expected|fine))?\.?$",
    re.IGNORECASE,
)
RAISES = re.compile(r"\braise[sd]?\b(.*?)(?:,|;|\.\s|$)")  # the words after "raises", up to the end of the clause
EXACT = re.compile(r"[`\"“\d]|\w(Error|Exception)\b|\b(no|not|nothing)\b")
LAST_TRY = re.compile(
    r"\b(all|both|after)( the)?( \w+)? (attempts|tries|retries)\b|\blast (attempt|try|retry)\b", re.IGNORECASE
)  # each permitted attempt failed
COUNTED = re.compile(
    r"\b(calls?|called|attempts?|tries|retries|delays?|sleeps?|slept|waits?|faults?|failures?)\b", re.IGNORECASE
)  # a result that shows the number
PATTERN = re.compile(
    r"\b(?:structural|creational|behavioral)-[a-z]+|^\W*(?:adapter|bridge|composite|decorator|facade|flyweight|proxy|abstract factory|builder|factory method|prototype|"
    r"singleton|chain of responsibility|command|iterator|mediator|memento|observer|state|strategy|template method|visitor)\b(?=\W*:| pattern)",
    re.IGNORECASE,
)  # a choice that is a design pattern
REFUSES = re.compile(r"\b(raise|reject|refuse|deny|decline)\b", re.IGNORECASE)  # the result of a refusal
KEEPS = re.compile(
    r"\b(unchanged|keep|leave|not (change|store|save|create|add|send|write|record|charge)|"
    r"(change|store|save|create|add|send|write|record|charge) (no|nothing)|CONTINUE TO)\b",
    re.IGNORECASE,
)
QUOTED = re.compile(r'"([^"]+)"|`([^`]+)`|“([^”]+)”')
CODE_NAME = re.compile(  # a call, a member, snake_case, UPPER_CASE or CamelCase
    r"\w\(|^\w+\.\w+\.\w+|^[a-z]+(?:_[a-z0-9]+)+$|^[A-Z]+(?:_[A-Z0-9]+)+$|^[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+$|^[a-z]+(?:[A-Z][a-z0-9]+)+$"
)
ROUTE = re.compile(r"(?:GET|POST|PUT|PATCH|DELETE) /|/(?:api|v\d)/")
SOURCE_FILE = re.compile(
    r"(?:[\w.-]+/)*[\w-]+\.(?:py|tsx?|jsx?|go|java|kt|swift|dart|rb|rs|cs|php|sql|vue)\b(?::\d+)?|(?:[\w.-]+/)+[\w.-]+:\d+"
)
ERROR_NAME = re.compile(
    r"\b(?:[A-Z][a-z0-9]+)+(?:Error|Exception)\b"
)  # a class also with no backticks. "GitHub" is not
PLACEHOLDER = re.compile(r"\b(TBD|TODO|FIXME|XXX)\b|\?\?\?|<(describe|name|fill|your|insert)[^>]*>", re.IGNORECASE)
CITE = re.compile(r"[\w./-]+\.\w+:\d+")
TEST_WORD = re.compile(r"\btests?\b", re.IGNORECASE)
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|spec|specs)/|(^|/)test_[^/]*$|[._-](test|spec)\.[^/]+$", re.IGNORECASE)
COMPOSE = re.compile(r"(^|/)(docker-)?compose\.ya?ml$")
STEP_TITLE = re.compile(
    r"^(implement|create|add|write|set ?up|define|extend|update|refactor|build|modify)\b", re.IGNORECASE
)
FULL_RUN_TITLE = re.compile(r"\b(run|verify|prove)\b.*\b(all|full|tests?|suite|implementation)\b", re.IGNORECASE)
ID = r"\d+\.\d+"
TASK_ID = re.compile(r"^\d+(\.\d+)?$")


@dataclass
class Finding:
    file: str
    line: int
    severity: str
    rule: str
    message: str
    subject: str = ""

    def __str__(self) -> str:
        return f"{self.file}:{self.line} {self.severity} {self.rule} {self.message}"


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
    loose: list[tuple[int, str]] = field(default_factory=list)
    optional_steps: list[str] = field(
        default_factory=list
    )  # steps marked "*", such as "- [ ] 2.3* …"  # fields in the text that belong in details

    def ids(self, key: str) -> list[str]:
        return re.findall(ID, self.fields.get(key, ""))

    @property
    def requirements(self) -> list[str]:
        return self.ids("requirements") + self.ids("bugfix")

    @property
    def files(self) -> list[str]:
        raw = re.sub(r"\([^)]*\)", "", self.fields.get("files", ""))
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
            if key not in ("requirements", "bugfix"):
                cur.loose.append((n, key))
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
        for key in ("kind", "design", "files", "verify", "start"):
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


def script_lines(doc: Doc, only: set[str] | None = None) -> set[int]:
    """The lines of each code block that has a language, except text and diff: the steps of a script are not a tree.
    With ONLY, the blocks of these languages."""
    found, language = set(), None
    for n in sorted(doc.code):
        if m := re.match(r"\s*(?:```+|~~~+)\s*(\w*)", doc.lines[n - 1]):
            language = m.group(1)
        elif language in only if only else language not in (None, "", "text", "diff"):
            found.add(n)
    return found


def crowded_steps(doc: Doc) -> list[int]:
    """Each comment that starts a new step of a shell script, with no empty line before it."""
    return [
        n
        for n in sorted(script_lines(doc, {"bash", "sh", "shell", "zsh"}))
        if doc.lines[n - 1].startswith("# ")
        and doc.lines[n - 2].strip()
        and not doc.lines[n - 2].startswith("#")
        and not re.match(r"\s*(```|~~~)", doc.lines[n - 2])
    ]


def tree_faults(doc: Doc) -> tuple[list[int], list[int]]:
    """The file trees that a reader cannot follow: each comment that is alone on its line, and each path in a flat list."""
    alone: list[int] = []
    flat: list[int] = []
    scripts = script_lines(doc)
    for s in (s for s in doc.sections if s.title.strip().lower() in FILE_PARTS):
        paths: list[int] = []
        entries, branches = 0, False
        files = s.title.strip().lower() != "design approach"  # its first block is a diagram and not a tree
        for n in (n for n in range(s.line + 1, s.end + 1) if n in doc.code and n not in scripts | doc.diagrams):
            line = doc.lines[n - 1]
            if re.match(r"\s*(```|~~~)", line):
                flat += paths if entries > 1 and not branches else []  # in a tree, hooks/useUpload.ts is clear
                paths, entries, branches = [], 0, False
            elif re.match(r"[+!-]?[\s│|]*(#|//)\s", line):
                alone.append(n)
            elif m := TREE_LINE.match(line):
                entries, branches = entries + 1, branches or bool(re.search(r"[├└]", m.group(2)))
                name = m.group(3).split()[0]
                if files and "/" in name.strip("/") and not name.endswith("/"):
                    paths.append(n)
    return alone, flat


def code_blocks(doc: Doc, area: Section) -> list[list[str]]:
    """The lines of each code block of a section, with no comment and no diagram."""
    out: list[list[str]] = []
    last = 0
    for n, line in code_lines(doc, area):
        if n in doc.diagrams:
            continue
        if not out or any(re.match(r"\s*(```|~~~)", doc.lines[i - 1]) for i in range(last + 1, n)):
            out.append([])
        out[-1].append(line)
        last = n
    return out


def all_new(lines: list[tuple[int, str]]) -> bool:
    """Each file of a tree with signs is new. A file with no sign is new if the folder above it is new."""
    above: list[tuple[int, bool]] = []  # the column of each open folder, and whether it is new
    new = []
    for m in (TREE_LINE.match(line) for _, line in lines):
        if not m:
            continue
        sign, column = m.group(1), m.start(3)
        while above and above[-1][0] >= column:
            above.pop()
        if sign in ("-", "!"):
            return False
        is_new = sign == "+" or bool(above and above[-1][1])
        if m.group(3).rstrip().endswith("/"):
            above.append((column, is_new))
        if is_new or not m.group(3).rstrip().endswith("/"):  # an old folder only shows the place of a new file
            new.append(is_new)
    return bool(new) and all(new)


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


def function_name(title: str) -> str:
    """The name that a call tree has: "renew" of `Library.renew(loan_id: int) -> Loan`, or the path of a route."""
    text = title.replace("`", "").strip()
    if m := ROUTE_PATH.match(text):
        return m.group(1)
    m = re.match(r"([\w.:#$]+)\s*(?:<[^>]*>)?\(", text)
    return re.split(r"[.:#]", m.group(1))[-1] if m else ""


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


def final_task(tasks: list[Task]) -> Task | None:
    """The task that runs the full suite. Only the verify-skill task and the verify-app task can come after it."""
    rest = [t for t in tasks if t.fields.get("kind", "").lower() not in ("verify-skill", "verify-app")]
    return rest[-1] if rest else None


class Linter:
    def __init__(self, spec: Spec):
        self.spec = spec
        self.found: list[Finding] = []

    def add(self, doc: Doc, line: int, severity: str, rule: str, message: str, subject: str = "") -> None:
        self.found.append(Finding(doc.name, max(line, 1), severity, rule, message, subject))

    def run(self, only: str | None = None) -> list[Finding]:
        checks = {"requirements": self.requirements, "bugfix": self.bugfix, "design": self.design, "tasks": self.tasks}
        for kind, doc in self.spec.docs.items():
            if only in (None, kind):
                self.sections(kind, doc)
                checks[kind](doc)
                self.layout(kind, doc)
                self.length(kind, doc)
        rank = {"error": 0, "warning": 1, "info": 2}
        return sorted(self.found, key=lambda f: (ORDER.index(f.file[:-3]), f.line, rank[f.severity], f.rule))

    def cases_in(self, s: Section) -> list[str]:
        return [c for c, (line, _) in self.spec.cases.items() if s.line < line <= s.end]

    # --- all artifacts
    def sections(self, kind: str, doc: Doc) -> None:
        wanted = list(MANDATORY[kind])
        if kind == "design" and self.spec.bugfix:
            wanted = [w for w in wanted if w[0] not in NOT_IN_BUGFIX] + MANDATORY["design-bugfix"]
        if kind == "design" and self.spec.first == "design":
            wanted += MANDATORY["design-first"]
        # A design of code has its flows. A design of systems, or one from before the flows, has its components.
        level, old = self.spec.state_value("design_level"), r"components and interfaces"
        if kind == "design" and level != "high" and not self.spec.bugfix and (doc.find(r"flows") or not doc.find(old)):
            why = "It names each flow, and each flow has a part with its files, call tree, pseudocode and test cases."
            drop = (
                r"error handling",
                r"testing strategy",
                r"data models?",
            )  # the flows have them. Data Models is optional
            wanted = [("Flows", r"flows", why) if w[1] == old else w for w in wanted if w[1] not in drop]
        for name, pattern, why in wanted:
            s = doc.find(pattern)
            if not s:
                self.add(doc, 1, "error", "SECTION_MISSING", f'no "{name}" section. {why}', name)
            elif not doc.body(s).strip():
                self.add(doc, s.line, "error", "SECTION_EMPTY", f'the "{name}" section has no content. {why}', name)
        for name, pattern, when in OPTIONAL.get(kind, []):
            if not doc.find(pattern):
                self.add(doc, 1, "info", "OPTIONAL", f'no "{name}" section. Add it if {when}.', name)
        for n, line in doc.prose():
            m = PLACEHOLDER.search(re.sub(r"`[^`]*`", "", line))
            if m:
                self.add(
                    doc,
                    n,
                    "warning",
                    "PLACEHOLDER",
                    f'"{m.group(0)}" is not final text. Write the content or remove it.',
                    m.group(0),
                )

    def layout(self, kind: str, doc: Doc) -> None:
        """The look of a spec: empty lines, a line between large parts, numbered criteria."""

        def first(key: str, hits: list[int], message: str) -> None:
            if hits:
                more = f" {len(hits) - 1} more in this file." if len(hits) > 1 else ""
                self.add(doc, hits[0], "warning", "LAYOUT", message + more, key)

        before = lambda n: doc.lines[n - 2].strip() if n > 1 and n - 1 not in doc.code else ""
        first(
            "heading",
            [s.line for s in doc.sections if s.line < len(doc.lines) and doc.lines[s.line].strip()],
            "put an empty line after the heading.",
        )
        first(
            "label",
            [
                n
                for n, l in doc.prose()
                if re.match(r"\*\*[^*]+\*\*", l) and before(n) and not before(n).startswith("#")
            ],
            "put an empty line before the bold label. Markdown joins it to the line before.",
        )
        first(
            "rule",
            [n for n, l in doc.prose() if l.strip() == "---" and before(n)],
            'put an empty line before "---". Markdown makes a heading of the line before.',
        )
        if kind == "requirements":
            first(
                "list",
                [c.line for c in self.spec.criteria if re.match(r"\W*\d+\.\d+", doc.lines[c.line - 1])],
                'write the criteria as a numbered list: "1. WHEN …". Other files cite item 1 of Requirement 2 as 2.1.',
            )
            area = doc.find(r"requirements", (2,))
            parts = [s for s in doc.children(area) if s.level == 3] if area else []
        else:
            parts = [s for s in doc.sections if s.level == 2] if kind == "design" else []
        open_ends = [s.line for s in parts[:-1] if [l for l in doc.lines[s.line : s.end] if l.strip()][-1:] != ["---"]]
        if kind == "design" and flows(doc):
            alone, flat = tree_faults(doc)
            first(
                "tree comment",
                alone,
                "this comment is alone on its line. In a file tree, it goes next to its file, on the same line.",
            )
            first(
                "script steps",
                crowded_steps(doc),
                "put an empty line before the comment of each step of a script.",
            )
            first(
                "flat tree",
                flat,
                "this is a list of paths and not a file tree. Write each folder on its own line, with its files below it: ├── and └──.",
            )
        first("parts", open_ends, f'put "---" between two {"requirements" if kind == "requirements" else "## parts"}.')

    def length(self, kind: str, doc: Doc) -> None:
        """Brief text: report each item that has more words than LIMIT."""

        def check(n: int, what: str, text: str, name: str = "") -> None:
            words = len(text.split())
            if words > LIMIT[what]:
                self.add(
                    doc,
                    n,
                    "warning",
                    "LONG",
                    f"{name or 'this ' + what} has {words} words. The limit is {LIMIT[what]}. Make it shorter or divide it.",
                    name or what,
                )

        for c in self.spec.criteria if kind in ("requirements", "bugfix") else []:
            check(c.line, "criterion", c.text, f"criterion {c.id}")
        for t in self.spec.tasks if kind == "tasks" else []:
            check(t.line, "task title", t.title, f"the title of task {t.id}")
        for part in doc.sections if kind == "requirements" else []:
            m = re.match(r"(Requirement \d+): (.*)", part.title)
            if m:
                check(part.line, "requirement title", m.group(2), f"the title of {m.group(1)}")
        owned = {c.line for c in self.spec.criteria} if kind in ("requirements", "bugfix") else set()
        intro, terms = doc.find(r"introduction"), doc.find(r"glossary")
        first = next((c.line for c in doc.children(intro)), intro.end + 1) if intro else 0
        if intro:
            check(intro.line, "introduction", " ".join(doc.lines[intro.line : first - 1]))
        for n in sorted(doc.code) if kind == "design" else ():
            m = re.search(r"(?:^|\s)(?:#|//|--)\s+(\S.*)", doc.lines[n - 1])
            if m and n not in doc.diagrams:
                check(n, "code comment", m.group(1))
        for n, line in doc.prose():
            text = line.strip()
            if (
                not text
                or n in owned
                or text.startswith(("#", "---"))
                or re.match(r"[|\s:-]+$", text)
                or (intro and intro.line < n < first)
            ):
                continue
            if terms and terms.line < n <= terms.end:
                check(n, "glossary term", text.replace("|", " "))
            elif text.startswith("|"):
                for cell in text.strip("|").split("|"):
                    check(n, "table cell", cell)
            elif kind == "tasks" and re.match(r"- \[.\]", text):
                if re.match(r"- \[.\]\*? \d+\.\d+", text):
                    check(n, "subtask", re.sub(r"^- \[.\]\*? \S+|\([^)]*\)", "", text))
            elif kind == "tasks" and re.match(r"(- )?\**Acceptance:", text):
                check(n, "acceptance point", text.split(":", 1)[1].lstrip("*"))
            elif kind == "tasks" and re.match(r"(- )?_", text):
                continue
            else:
                check(n, "list item" if re.match(r"([-*]|\d+[.)])\s", text) else "paragraph", text)

    # --- requirements and bugfix
    def ids(self, doc: Doc) -> None:
        seen: dict[str, int] = {}
        for c in self.spec.criteria:
            if c.id in seen:
                self.add(
                    doc,
                    c.line,
                    "error",
                    "CRIT_ID",
                    f"criterion {c.id} is already on line {seen[c.id]}. Give it a new number.",
                    c.id,
                )
            seen.setdefault(c.id, c.line)

    def wording(self, doc: Doc) -> None:
        for c in self.spec.criteria:
            m = VAGUE.search(c.text)
            if m:
                self.add(
                    doc,
                    c.line,
                    "warning",
                    "CRIT_VAGUE",
                    f'criterion {c.id}: a test cannot measure "{m.group(0)}". Give a number or an exact result.',
                    c.id,
                )
            if len(re.findall(r"\bSHALL\b", c.text)) > 1:
                self.add(
                    doc,
                    c.line,
                    "warning",
                    "CRIT_COMPOUND",
                    f"criterion {c.id} has more than one SHALL. Divide it, so that one test covers one criterion.",
                    c.id,
                )
            if re.search(r"\bSHALL NOT (implement|use|include|support|provide)\b", c.text):
                self.add(
                    doc,
                    c.line,
                    "warning",
                    "CRIT_NONGOAL",
                    f'criterion {c.id} states something that you do not build. Move it to "Out of scope" or "Constraint".',
                    c.id,
                )

    def technical(self, doc: Doc) -> None:
        """requirements.md says what people see. The design names the classes, the functions, the routes and the files."""
        names: dict[str, int] = {}
        for n, line in doc.prose():
            text = re.sub(r"<[^<>`]*>", "", line)  # a placeholder in a message
            spans = re.findall(r"`([^`]+)`", text)
            found = SOURCE_FILE.findall(text) + ERROR_NAME.findall(re.sub(r"`[^`]*`", "", text))
            for span in spans:
                if not SOURCE_FILE.search(span) and (ROUTE.match(span) or (" " not in span and CODE_NAME.search(span))):
                    found.append(span)
            for name in found:
                names.setdefault(name, n)
        for name, line in names.items():
            self.add(
                doc,
                line,
                "warning",
                "REQ_TECHNICAL",
                f"`{name}` is a name of the code. Write what a person sees, and leave the name to the design.",
                name,
            )

    def requirements(self, doc: Doc) -> None:
        self.ids(doc)
        self.wording(doc)
        self.technical(doc)
        items = success_criteria(doc)
        for label, what in (
            ("Flow", "a main flow that must work"),
            ("Typical input", "an input that people really use"),
        ):
            if not any(i.startswith(label) for i in items):
                self.add(
                    doc,
                    1,
                    "error",
                    "REQ_READY",
                    f'"### Success Criteria" has no "- **{label}:** …" item. Name {what}. The review uses this list as its quality bar.',
                    label,
                )
        scope = doc.find(r"out of scope", (2,))
        if not scope or not doc.body(scope).strip():
            self.add(
                doc,
                scope.line if scope else 1,
                "error",
                "REQ_READY",
                'no "## Out of Scope" section with text. List what the user decided not to build, or write "Nothing". The review uses it to select fix now or later.',
                "Out of Scope",
            )
        area = doc.find(r"requirements", (2,))
        heads = [s for s in doc.children(area) if s.level == 3] if area else []
        if area and not heads:
            self.add(doc, area.line, "error", "REQ_HEADING", 'no "### Requirement N: Title" heading.', "requirements")
        for number, s in enumerate(heads, 1):
            m = re.fullmatch(r"Requirement (\d+): \S.*", s.title)
            if not m or int(m.group(1)) != number:
                self.add(
                    doc,
                    s.line,
                    "error",
                    "REQ_HEADING",
                    f'"{s.title}" is not correct. Use "### Requirement {number}: Title".',
                    str(number),
                )
            num = m.group(1) if m else str(number)
            body = doc.body(s)
            story = re.search(r"\*\*User Story:?\*\*:?\s*(.*)", body)
            if not story or not re.search(
                r"\bas\b.*\bI (want|need)\b.*\bso that\b|\b(when|if)\b.*\bI (want|expect|need)\b",
                story.group(1),
                re.IGNORECASE,
            ):
                self.add(
                    doc,
                    s.line,
                    "error",
                    "REQ_STORY",
                    f'requirement {num} has no complete user story. Use "**User Story:** As a …, I want …, so that …".',
                    num,
                )
            elif re.match(r"as (a |an |the )?system\b", story.group(1), re.IGNORECASE):
                self.add(
                    doc,
                    s.line,
                    "warning",
                    "STORY_ACTOR",
                    f"requirement {num}: the system is not a user. Name the person who gets the benefit.",
                    num,
                )
            own = [c for c in self.spec.criteria if s.line < c.line <= s.end]
            if not own:
                self.add(doc, s.line, "error", "CRIT_NONE", f"requirement {num} has no acceptance criterion.", num)
            for k, c in enumerate(own, 1):
                if c.id != f"{num}.{k}":
                    self.add(doc, c.line, "error", "CRIT_ID", f"criterion {c.id} must be {num}.{k}.", c.id)
            self.refusals(doc, s, num, own)
        for c in self.spec.criteria:
            if not re.match(r"(WHEN|WHILE|IF|WHERE|THE)\b", c.text) or not re.search(r"\bSHALL\b", c.text):
                self.add(
                    doc,
                    c.line,
                    "error",
                    "CRIT_EARS",
                    f"criterion {c.id} is not in EARS form. Start with WHEN, WHILE, IF, WHERE or THE, and use SHALL.",
                    c.id,
                )
        if self.spec.criteria and not any(
            re.match(r"IF\b", c.text)
            or re.search(r"\b(reject|error|fail|raise|refuse|invalid|empty|unknown|not exist)", c.text, re.IGNORECASE)
            for c in self.spec.criteria
        ):
            self.add(
                doc,
                area.line if area else 1,
                "warning",
                "CRIT_NO_FAILURE",
                "no criterion states what occurs when an input is wrong or an operation fails.",
                "failure",
            )

    def check_commands(self, doc: Doc, tasks: list[Task], last: Task, details: dict) -> None:
        """The final task runs the lint, format and type checks of the project one time."""
        for t in tasks:
            info = details.get(t.id)
            given = info.get("checks") if isinstance(info, dict) else None
            if given is None:
                continue
            problem = check_form(given) if t is last else 'only the final task has "checks"'
            if problem:
                self.add(doc, t.line, "error", "CHECKS", f"task {t.id}: {problem}.", t.id)
                return
        wanted = (self.spec.state_value("checks") or {}).get("want", [])
        absent = [k for k in wanted if k not in last.checks]
        if absent:
            self.add(
                doc,
                last.line,
                "error",
                "CHECKS",
                f'the "checks" of the final task ({last.id}) have no {" and no ".join(absent)} command. The project has these tools, or this plan adds them.',
                last.id,
            )

    def refusals(self, doc: Doc, head: Section, num: str, own: list[Criterion]) -> None:
        """A refusal is an IF criterion whose result refuses the action. It needs its own requirement and its unchanged state."""
        results = [(c, c.text.partition("SHALL")[2]) for c in own if re.match(r"IF\b", c.text)]
        # A criterion that refuses and also says what it keeps is complete.
        bare = [(c, r) for c, r in results if REFUSES.search(r) and not KEEPS.search(r)]
        if not bare:
            return
        # Two criteria with the same quoted message are two sides of one refusal. `loan is late: 1` and `loan is late: <id>` are the same.
        kinds = {
            tuple(re.sub(r"<[^<>]*>|\d+", "#", m) for q in QUOTED.findall(r) if " " in (m := "".join(q))) or c.id
            for c, r in bare
        }
        if len(kinds) > 1:
            self.add(
                doc,
                head.line,
                "warning",
                "REFUSAL_MIXED",
                f"requirement {num} has more than one refusal ({', '.join(c.id for c, _ in bare)}). Give each refusal its own requirement.",
                num,
            )
        if not any(KEEPS.search(r) and not REFUSES.search(r) for _, r in results):
            self.add(
                doc,
                bare[0][0].line,
                "warning",
                "REFUSAL_STATE",
                f"requirement {num}: no IF criterion states what stays unchanged after the refusal of {bare[0][0].id}.",
                num,
            )

    def bugfix(self, doc: Doc) -> None:
        self.ids(doc)
        self.wording(doc)
        intro = doc.find(r"introduction")
        if intro:
            m = re.search(
                r"(\*\*|### )Reproduction( Steps)?:?(\*\*)?:?.*\n+\s*1[.)]\s+\S", doc.body(intro), re.IGNORECASE
            )
            if not m:
                self.add(
                    doc,
                    intro.line,
                    "error",
                    "BUG_REPRO",
                    'no numbered list below "### Reproduction Steps" in the Introduction.',
                    "repro",
                )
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
                self.add(
                    doc,
                    section.line,
                    "error",
                    "CRIT_NONE",
                    f"the {group} behavior has no criterion {prefix}.1.",
                    prefix,
                )
            for k, c in enumerate(own, 1):
                if c.id != f"{prefix}.{k}":
                    self.add(doc, c.line, "error", "CRIT_ID", f"criterion {c.id} must be {prefix}.{k}.", c.id)
                if not ok(c.text):
                    self.add(doc, c.line, "error", "BUG_FORM", f"criterion {c.id} must have the form: {form}.", c.id)
        for e in (c for c in self.spec.criteria if c.group == "expected"):
            for u in (c for c in self.spec.criteria if c.group == "unchanged"):
                if overlap(e.text, u.text) >= 0.6:
                    self.add(
                        doc,
                        e.line,
                        "warning",
                        "BUG_OVERLAP",
                        f"criteria {e.id} and {u.id} state almost the same rule. A behavior is expected or unchanged, not both.",
                        e.id,
                    )

    # --- design
    def design(self, doc: Doc) -> None:
        spec = self.spec
        known = {c.id for c in spec.criteria}
        testing = doc.find(r"testing strategy", (2,))
        named = flows(doc)
        if spec.bugfix and (extra := doc.find(r"flows")):
            self.add(
                doc,
                extra.line,
                "warning",
                "FLOW_PART",
                "a bugfix has no flows. Put the code in Fix Implementation, and the test cases in Testing Strategy.",
                "flows of a bugfix",
            )
        flow_cases = [s for part in named.values() if (s := flow_part(doc, part, "Test Cases"))]
        tested = flow_cases[0] if flow_cases else testing
        at = tested.line if tested else 1
        if tested and spec.cases and not spec.seams:
            self.add(
                doc,
                at,
                "error",
                "SEAM_NONE",
                'no line above the test cases names its seam. Write "Test the rule through `<interface>` (small):".'
                if named
                else 'the Testing Strategy names no seam. Add "- **S1**: <interface>. Catches: … Misses: …".',
                "seams",
            )
        if tested and not spec.cases:
            self.add(
                doc,
                at,
                "error",
                "CASE_NONE",
                'the design has no test case. Add "- **TC-1**: <scenario> → <expected> (1.1)".',
                "cases",
            )
        covered: set[str] = set()
        tables = [line for line, _ in spec.cases.values() if doc.lines[line - 1].lstrip().startswith("|")]
        if tables:
            self.add(
                doc,
                tables[0],
                "warning",
                "LAYOUT",
                'write the test cases as a list: "- **TC-1**: <scenario> → <expected> (1.1)", in the groups Unit Tests, Integration Tests, Edge Cases and User Interface Tests.',
                "case table",
            )
        names = ("Unit Tests", "Integration Tests", "Edge Cases", UI_TESTS, E2E_GROUP) + (
            ("Exploration Tests", "Preservation Tests") if spec.bugfix else ()
        )
        groups = [s for s in doc.children(testing) if s.level == 3] if testing else []
        groups += [g for s in flow_cases for g in doc.children(s) if g.level == 4]
        for s in groups:
            if s.title.lower() not in {g.lower() for g in names} and any(
                s.line < line <= s.end and line not in tables for line, _ in spec.cases.values()
            ):
                self.add(
                    doc,
                    s.line,
                    "warning",
                    "LAYOUT",
                    f'"{s.title}" is not a test group. Use {", ".join(names)}.',
                    f"group {s.title}",
                )
        for case, (line, _) in spec.cases.items():
            group = next((s.title for s in groups if s.line < line <= s.end), "")
            in_e2e = group.lower() == E2E_GROUP.lower()
            if in_e2e != (case in spec.large_cases):
                self.add(
                    doc,
                    line,
                    "warning",
                    "LAYOUT",
                    f"{case} is in {group or 'no group'}. A case at a large seam goes in {E2E_GROUP}, and only such a case.",
                    f"e2e {case}",
                )
        for case, (line, cells) in spec.cases.items():
            if not doc.lines[line - 1].lstrip().startswith("|") and re.search(
                r"`[^`]*[(=][^`]*`", " ".join(cells[1:3])
            ):
                self.add(
                    doc,
                    line,
                    "warning",
                    "LAYOUT",
                    f"{case} has code. Write the scenario and the result in plain words, with the exact values.",
                    case,
                )
            if len(cells) != 4 or not all(cells):
                self.add(
                    doc,
                    line,
                    "error",
                    "CASE_FIELD",
                    f'{case} is not complete. Write "- **{case}**: <scenario> → <expected> (<criteria>)", below a line that names the seam, such as {"through `Library` (small):" if named else "(S1)"}.',
                    case,
                )
                continue
            seam, _, expected, crits = cells
            if not seams_of(seam, spec.seams):
                self.add(
                    doc,
                    line,
                    "error",
                    "CASE_REF",
                    f'{case} names the seam "{seam}", which the design does not define.',
                    case,
                )
            ids = re.findall(ID, crits)
            unknown = [i for i in ids if i not in known] if known else []
            if unknown or (not ids and not (case in spec.proof)) and known:
                self.add(
                    doc,
                    line,
                    "error",
                    "CASE_REF",
                    f"{case} covers {', '.join(unknown) or 'no criterion'}. Name criteria that exist.",
                    case,
                )
            covered |= set(ids)
            if VAGUE_RESULT.match(expected.strip("`* ")):
                self.add(
                    doc,
                    line,
                    "warning",
                    "CASE_VAGUE",
                    f'{case}: "{expected}" is not an expected result. Write the exact value or message.',
                    case,
                )
            elif any(not EXACT.search(m) for m in RAISES.findall(expected)):
                self.add(
                    doc,
                    line,
                    "warning",
                    "CASE_VAGUE",
                    f"{case} says that the code raises, but not what. Write the error and its message.",
                    case,
                )
        self.app_checks(doc, at, known)
        level = spec.state_value("design_level")
        self.design_approach(doc, level)
        self.level(doc, level)
        self.interface(doc, level)
        limit = {c.id for c in spec.criteria if LAST_TRY.search(c.text)}
        tries = [
            (case, line, cells[2])
            for case, (line, cells) in spec.cases.items()
            if len(cells) == 4 and limit & set(re.findall(ID, cells[3]))
        ]
        if tries and not any(COUNTED.search(result) for _, _, result in tries):
            case, line, _ = tries[0]
            self.add(
                doc,
                line,
                "warning",
                "CASE_ATTEMPTS",
                f"{', '.join(c for c, _, _ in tries)}: no result shows the number of attempts, so code with fewer attempts passes. Give one failure more than the limit, and write which failures are left or the number of calls.",
                case,
            )
        for pid, (s, ids) in spec.properties.items():
            unknown = [i for i in ids if i not in known] if known else []
            if not ids and known:
                self.add(
                    doc, s.line, "error", "PROP_FORM", f'{pid} has no "**Validates: Requirements X.Y**" line.', pid
                )
            elif unknown:
                self.add(
                    doc, s.line, "error", "PROP_FORM", f"{pid} validates {', '.join(unknown)}, which do not exist.", pid
                )
            covered |= set(ids)
        props = doc.find(r"correctness properties", (2,))
        if props and not spec.properties and len(re.sub(r"\W+", " ", doc.body(props)).split()) < 8:
            self.add(
                doc,
                props.line,
                "error",
                "PROP_NONE",
                'no property and no reason. Add "### Property 1: …" or "**No property:** <reason>".',
                "properties",
            )
        for sid, n in spec.seams.items():
            if spec.seam_sizes.get(sid) == "large" and not re.search(
                r"framework:?\**\s+[\w@]", doc.lines[n - 1], re.IGNORECASE
            ):
                self.add(
                    doc,
                    n,
                    "warning",
                    "SEAM_TOOL",
                    f"{sid} is a large seam and names no framework. Add {'in the framework <name>' if named else 'Framework: <name>'}. Ask the user if the request does not name it.",
                    sid,
                )
            if not spec.seam_sizes.get(sid):
                self.add(
                    doc,
                    n,
                    "warning",
                    "SEAM_SIZE",
                    f"{sid} has no size. Write {'through ' + sid + ' (small):' if named else '- **' + sid + '** (small): …'} Small: no I/O. Medium: localhost, a database. Large: a browser or external services.",
                    sid,
                )
        for n, line in doc.prose() if named else ():
            m = SEAM_LINE.search(line)
            size = m.group(2).lower() if m and m.group(2) else ""
            if m and size and spec.seam_sizes.get(m.group(1), size) not in (size, ""):
                self.add(
                    doc,
                    n,
                    "warning",
                    "SEAM_SIZE",
                    f"{m.group(1)} is {size} here and {spec.seam_sizes[m.group(1)]} above. One seam has one size.",
                    f"{m.group(1)} {size}",
                )
        by_case = {
            i
            for c, (_, cells) in spec.cases.items()
            if len(cells) == 4 and c not in spec.large_cases
            for i in re.findall(ID, cells[3])
        }
        if spec.cases:
            for c in spec.criteria:
                if c.id in covered and c.id not in by_case:
                    self.add(
                        doc,
                        at,
                        "error",
                        "CRIT_UNTESTED",
                        f"only a property or an end-to-end case covers criterion {c.id}. Those steps are optional, so add a test case at a small or medium seam.",
                        c.id,
                    )
                elif c.id not in covered:
                    self.add(
                        doc,
                        at,
                        "error",
                        "CRIT_UNTESTED",
                        f"no test case and no property covers criterion {c.id}.",
                        c.id,
                    )
        choices = doc.find(r"key (design )?decisions")
        for n, line in doc.prose(choices.line, choices.end) if choices else ():
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
            if (
                len(cells) == 3
                and (m := PATTERN.search(cells[1]))
                and not re.search(r"\bcosts?\b", cells[2], re.IGNORECASE)
            ):
                name = m.group().strip("*`_ ")
                self.add(
                    doc,
                    n,
                    "warning",
                    "PATTERN_COST",
                    f'"{name}" has no cost. Read the file of the pattern. Then write the condition that the facts meet, and "Cost: …".',
                    name,
                )
        alt = doc.find(r"alternatives considered")
        if alt:
            shapes = [s for s in doc.children(alt) if re.match(r"Shape\b", s.title, re.IGNORECASE)]
            no_code = [s.title for s in shapes if not any(n in doc.code for n in range(s.line, s.end + 1))]
            body = doc.body(alt)
            problems = []
            if len(shapes) < 2:
                problems.append('it needs two headings, "Shape A: …" and "Shape B: …"')
            if no_code:
                problems.append(f"no signatures in a code block for: {', '.join(no_code)}")
            if not re.search(r"\*\*Reason:?\*\*:?\s*\S", body):
                problems.append('no "**Reason:**" for the rejected shape')
            if problems:
                self.add(
                    doc,
                    alt.line,
                    "error",
                    "ALT_SHAPE",
                    f"Alternatives Considered is not complete: {'. '.join(problems)}.",
                    "alternatives",
                )
        blasts = blast_parts(doc)
        fact = lambda s: re.search(r"\*\*Safety fact:?\*\*:?\s*\S", doc.body(s), re.IGNORECASE)
        for blast in blasts:
            proof = re.search(r"\*\*Proof:?\*\*:?\s*.*TC-\d", doc.body(blast))
            alone = not any(fact(s) for s in blasts) and blast is blasts[0]  # one flow has the fact of the change
            if alone or bool(fact(blast)) != bool(proof) or any(p not in spec.cases for p in spec.proof):
                self.add(
                    doc,
                    blast.line,
                    "error",
                    "BLAST_FACT",
                    'the Blast Radius needs "**Safety fact:** <one fact>" and "**Proof:** TC-n", where TC-n is a test case.',
                    "fact",
                )
            risks = next(
                (s for s in doc.children(blast) if re.match(r"risks?\b|confirmed risks?\b", s.title, re.IGNORECASE)),
                None,
            )
            rows = [(n, l) for n, l in doc.prose(blast.line + 1, blast.end) if l.startswith("|")][2:]
            if risks:
                rows += [
                    (n, l) for n, l in doc.prose(risks.line + 1, risks.end) if re.match(r"\s*([-*]|\d+\.)\s+\S", l)
                ]
            for n, line in rows:
                if not CITE.search(line) and not re.match(r"\s*[-*]\s+none\b", line, re.IGNORECASE):
                    self.add(
                        doc,
                        n,
                        "warning",
                        "BLAST_CITE",
                        "this risk cites no file:line. Cite the code that can break.",
                        f"risk@{line.strip()[:40]}",
                    )
        plan = doc.find(r"implementation (plan|approach|phases)", (2,))
        if plan:
            self.add(
                doc,
                plan.line,
                "warning",
                "PLAN_DUPLICATE",
                f'"{plan.title}" repeats tasks.md. Remove it, so that the plan has one place.',
                "plan",
            )

    def selection(self) -> dict:
        """The design approach and the folders that the user selected, in a new project or for a restructure."""
        return self.spec.state_value("restructure") or self.spec.state_value("project") or {}

    def design_approach(self, doc: Doc, level: str | None) -> None:
        """The design names its design approach. A selected one also has its diagram, its tree and its import rules."""
        if self.spec.bugfix:
            return
        s, table = doc.find(r"design approach", (3,)), doc.find(r"flows")
        chosen = self.selection().get("approaches") or {}

        def wrong(message: str, subject: str) -> None:
            self.add(doc, s.line if s else 1, "error", "DESIGN_APPROACH", message, subject)

        if s and table and s.line > table.line:
            message = "Design Approach comes before Flows, because each flow obeys it."
            self.add(doc, s.line, "warning", "DESIGN_APPROACH", message, "order")
        if not s:
            message = 'Architecture has no "### Design Approach".'
            if chosen:
                wrong(f"{message} The user selected {', '.join(chosen.values())}.", "section")
            elif level == "high" or (level == "low" and table):
                message += " Name the design approach of the code in one or two sentences."
                self.add(doc, 1, "warning", "DESIGN_APPROACH", message, "section")
            return
        for app, name in chosen.items():
            title = app_title(app)
            label = lambda parts: parts[0].replace("**", "")
            parts = next((p for p in approach_apps(doc) if label(p).lower().startswith(f"{app.lower()}:")), [""])
            if any(part.strip().lower() not in parts[0].lower() for part in name.split("+")):
                wrong(f'no line names the choice of the user. Write "**{title}:** {name}".', app)
                continue
            items = " ".join(parts[1:])
            if not label(parts).startswith(f"{title}:") or "**Why" not in items or "**Rejected" not in items:
                self.add(
                    doc,
                    s.line if s else 1,
                    "warning",
                    "DESIGN_APPROACH",
                    f'write "**{title}:** {name}" on its own line. Below it, write "- **Why:** <the fact>", and '
                    '"- **Rejected:** <option>, because <reason>" for each other option.',
                    f"{app} form",
                )
        if chosen and len(code_blocks(doc, s)) < 2:
            wrong("Design Approach needs two ```text blocks: the diagram, and the tree that the user selected.", "tree")
        if chosen and not parse_table(doc, s, "folder", "holds", "can import"):
            wrong('Design Approach has no table "| Folder | Holds | Can import |".', "table")

    def level(self, doc: Doc, level: str | None) -> None:
        """The parts that a design needs at its level. A complete spec has no state, so it has no level."""
        has_code = lambda s: any(n in doc.code for n in range(s.line, s.end + 1))
        fix = doc.find(r"fix implementation", (2,))
        if level == "low":
            self.code_first(doc)
            if fix and not has_code(fix):
                self.add(
                    doc,
                    fix.line,
                    "warning",
                    "LEVEL_PART",
                    "level low: Fix Implementation has no code. Write the fix as a ```diff block.",
                    "fix",
                )
            elif fix and not any(
                FIX_FILE.match(doc.lines[n - 1]) for n in range(fix.line, fix.end + 1) if n in doc.code
            ):
                self.add(
                    doc,
                    fix.line,
                    "warning",
                    "LEVEL_PART",
                    'level low: the diff of Fix Implementation names no file. Start it with "--- a/<path>" and "+++ b/<path>".',
                    "fix file",
                )
        if self.spec.bugfix:
            return
        parts = doc.find(r"components and interfaces", (2,))
        named = flows(doc) if level == "low" else {}
        if level == "low":
            self.flows(doc, named)
        if not parts and not named:
            return
        if level == "high" and parts:
            area, alt = doc.find(r"architecture", (2,)), doc.find(r"alternatives considered")
            lines = range(area.line + 1, area.end + 1) if area else ()
            if area and not any(
                re.match(r"\s*```+\s*mermaid|!\[", doc.lines[n - 1])
                for n in lines
                if not (alt and alt.line <= n <= alt.end)
            ):
                self.add(
                    doc,
                    area.line,
                    "warning",
                    "LEVEL_PART",
                    "level high: the Architecture has no diagram. Add a ```mermaid block with the systems and the data flow.",
                    "diagram",
                )
            known = parse_table(doc, parts, "component", "responsibility")
            messages = parse_table(doc, parts, "message", "from", "to")
            if known is None:
                self.add(
                    doc,
                    parts.line,
                    "warning",
                    "LEVEL_PART",
                    'level high: there is no component table. Add "| Component | Responsibility |".',
                    "component table",
                )
            if messages is None:
                self.add(
                    doc,
                    parts.line,
                    "warning",
                    "LEVEL_PART",
                    'level high: there is no message table. Add "| Message | From | To | Data | On failure |".',
                    "message table",
                )
            plain = lambda text: text.strip("*` ").lower()
            names = {plain(row["component"]) for _, row in known or []}
            for n, row in messages or []:
                receivers = [r for r in re.split(r"\s*,\s*", row.get("to", "")) if plain(r)]
                lost = [r for r in receivers if known is not None and plain(r) not in names]
                if lost or not receivers:
                    what = (
                        f"goes to {', '.join(lost)}, which the component table does not have"
                        if lost
                        else "has no receiver"
                    )
                    self.add(
                        doc,
                        n,
                        "warning",
                        "MESSAGE_LOST",
                        f"the message {row['message']} {what}. Name the component that handles it.",
                        plain(row["message"]),
                    )
        elif level == "low":
            functions = [f for s in named.values() for f in flow_functions(doc, s)]
            for s in functions or [c for c in (doc.children(parts) if parts else []) if c.level == 3]:
                if not re.search(r"\(|\w: *\w", " ".join(re.findall(r"`([^`]*)`", s.title))) and not has_code(s):
                    self.add(
                        doc,
                        s.line,
                        "warning",
                        "LEVEL_PART",
                        f'level low: "{s.title}" has no signature. Write it in the heading or in a code block, with types.',
                        s.title,
                    )
            data = doc.find(r"data models?", (2,))
            none = r"|\b(no|none)\b" if not named else ""  # a design with flows leaves the part out
            if (
                data
                and not has_code(data)
                and not re.search(r"^\s*\||`[^`]+:[^`]+`" + none, doc.body(data), re.IGNORECASE | re.MULTILINE)
            ):
                self.add(
                    doc,
                    data.line,
                    "warning",
                    "LEVEL_PART",
                    "level low: Data Models has no exact type. Write the type or the schema in a code block, with each constraint.",
                    "data",
                )

    def code_first(self, doc: Doc) -> None:
        """At level low, a part shows its process as code. Prose is only what the code cannot show."""
        for top in [s for s in doc.sections if s.level == 2 and not NOT_CODE.fullmatch(s.title.strip())]:
            thirds = [c for c in doc.children(top) if c.level == 3]
            functions = flow_functions(doc, top)  # each one is a part of its own
            thirds = [
                c for c in thirds if c.title.lower() not in ("test cases", "blast radius")
            ]  # prose is right there
            parts = [c for c in thirds if not functions or c.title.lower() != "implementation"] + functions
            for s in parts or [top]:
                text = [l.strip() for _, l in doc.prose(s.line + 1, s.end)]
                text = [l for l in text if l and not l.startswith(("|", "#", "---"))]
                words = sum(len(l.split()) for l in text)
                steps = sum(bool(re.match(r"\d+[.)]\s", l)) for l in text)
                code = any(n in doc.code for n in range(s.line, s.end + 1))
                if words > PROSE[code] or (steps > 1 and not code):
                    what = f"{steps} steps" if steps > 1 and not code else f"{words} words of prose"
                    self.add(
                        doc,
                        s.line,
                        "warning",
                        "CODE_FIRST",
                        f'level low: "{s.title}" has {what}{"" if code else " and no code"}. Write it as pseudocode with short comments, or as a table.',
                        s.title,
                    )

    def interface(self, doc: Doc, level: str | None) -> None:
        """The interface of a design: a part of each flow at level low, and the part User Interface at level high."""
        if self.spec.bugfix:
            return
        if level == "low":
            self.file_changes(doc)
            for part in filter(None, flows(doc).values()):
                self.flow_interface(doc, part)
            self.look(doc, doc.find(r"theme", (3,)))
            return
        ui = doc.find(r"user interface", (2,))
        if level != "high" or not ui:
            return
        found = {c.title.strip().lower(): c for c in doc.children(ui) if c.level == 3}
        for name in UI_PARTS:
            s = found.get(name.lower())
            shown = s and (
                any(n in doc.code for n in range(s.line, s.end + 1)) or (name == "State" and "|" in doc.body(s))
            )
            if not shown:
                self.add(
                    doc,
                    s.line if s else ui.line,
                    "warning",
                    "UI_PART",
                    f'User Interface: "### {name}" {"has no code block" if s else "is not there"}. templates/design-high.md has its form.',
                    name,
                )
        errors = doc.find(re.escape(UI_ERRORS), (3,))
        tests = [s for s in doc.sections if s.level == 3 and s.title.strip().lower() == UI_TESTS.lower()]
        shown = {
            ("Error Handling", UI_ERRORS, "table"): errors and re.search(r"^\s*\|", doc.body(errors), re.MULTILINE),
            ("Testing Strategy", UI_TESTS, "test case"): any(self.cases_in(s) for s in tests),
        }
        for (top, name, thing), there in shown.items():
            area = doc.find(top.lower(), (2,))
            if area and not there:
                self.add(
                    doc,
                    area.line,
                    "warning",
                    "UI_PART",
                    f'the design has no "{name}" with a {thing}. templates/design-high.md has its form and its place.',
                    name,
                )
        if errors:
            self.error_forms(doc, errors)
        self.look(doc, found.get("theme"))
        self.untested_views(doc, [found.get("view states"), errors], tests)

    def flow_interface(self, doc: Doc, flow: Section) -> None:
        """What a user sees in one flow. A view file in the file tree shows that the flow needs it."""

        def wrong(line: int, message: str, subject: str) -> None:
            self.add(doc, line, "warning", "UI_PART", f"{flow.title}: {message}", f"{flow.title} {subject}")

        ui, tree, files = (flow_part(doc, flow, name) for name in ("User Interface", "Call Tree", "Files"))
        if not ui:
            lines = code_lines(doc, files) if files else []
            for n, line in lines:
                views = [v for v in VIEW_FILE.findall(line) if not TEST_FILE.search(v)]
                if views and line[:1] in (("+", "!") if any(l[:1] in ("+", "!", "-") for _, l in lines) else line[:1]):
                    wrong(
                        n,
                        f'the flow changes the view {views[0]}, and there is no "### User Interface". templates/user-interface.md has its form.',
                        "user interface",
                    )
                    break
            return
        blocks = code_blocks(doc, ui)
        parts = [b for b in blocks if any(re.match(r"[+-]?\s*<\w|[+-]?\s*[A-Z]\w*\s*$", l) for l in b)]
        if not parts:
            wrong(ui.line, "User Interface has no component tree. Write one component on each line.", "component tree")
        elif all(l.startswith("+") for b in parts for l in b):
            wrong(
                ui.line,
                "each component is new, so the + signs tell nothing. Write the tree in a ```text block with no signs.",
                "signs of the component tree",
            )
        rows = parse_table(doc, ui, "when", "the user sees")
        if not rows:
            wrong(
                ui.line,
                'User Interface has no table "| When | The user sees | The user can |". It has one row for each wait and each failure.',
                "table",
            )
        cases = doc.find(re.escape(UI_TESTS), (4,)) and flow_part(doc, flow, "Test Cases")
        tests = [c for c in doc.children(cases) if c.title.strip().lower() == UI_TESTS.lower()] if cases else []
        if not any(self.cases_in(s) for s in tests):
            wrong(ui.line, f'Test Cases has no "#### {UI_TESTS}" with a test case.', "tests")
        calls = [line for _, line in code_lines(doc, tree)] if tree else []
        if calls and not (COMPONENT.match(calls[0]) and any(EVENT.match(l) for l in calls)):
            self.add(
                doc,
                tree.line if tree else ui.line,
                "warning",
                "UI_BEHAVIOR",
                f'the call tree of {flow.title} does not start on the screen. Start with the component, then "on(<event>)", then the hook, the request and each answer.',
                flow.title,
            )
        seen = " ".join(doc.body(s) for s in doc.children(cases)) if tests and cases else ""
        for n, row in rows or []:
            when, cell = row["when"].strip("*` "), row["the user sees"]
            # The first sentence has the form. A later one says what stays: "The dialog stays"
            form = re.sub(r'"[^"]*"|“[^”]*”', "", cell).split(". ")[0]
            if FAILURE.search(when) and not (ERROR_FORM.search(re.sub(r"`[^`]*`", "", form)) and "`" in form):
                self.add(
                    doc,
                    n,
                    "warning",
                    "UI_ERROR",
                    f'"{when}" does not say how the user sees it. Write its form and its component, such as "inline message in `<Alert>`". The forms are: inline message, banner, toast, dialog, error view, system notification, status line.',
                    when,
                )
            for text in re.findall(r'"([^"]+)"|“([^”]+)”', cell) if seen else ():
                self.shown_text(doc, n, "User Interface", "".join(text), seen)

    def file_changes(self, doc: Doc) -> list[tuple[int, str]]:
        """The changed lines of the file trees, with no comment. A design from before the flows has one tree in
        File Changes or Folder Structure. An older one has Systems Touched."""
        if doc.find(r"flows"):
            areas = [flow_part(doc, s, "Files") for s in flows(doc).values()]
            return [l for s in [*areas, doc.find(r"project files")] if s for l in self.file_tree(doc, s)]
        s = doc.find(r"file changes|folder structure")
        if not s:
            if doc.find(r"components and interfaces") and not doc.find(r"systems touched"):
                self.add(
                    doc,
                    1,
                    "error",
                    "SECTION_MISSING",
                    'no "File Changes" section. It shows each file that the change adds, removes or edits. If each file is new, its name is "Folder Structure".',
                    "File Changes",
                )
            return []
        if s.title.strip().lower().startswith("folder"):
            self.selected_folders(doc, s)
            files = code_lines(doc, s)
            signs = code_lines(doc, s, "diff") or [l for _, l in files if re.match(r"[+!-](?!-)", l)]
            if signs or not files:
                self.add(
                    doc,
                    s.line,
                    "warning",
                    "FILE_CHANGES",
                    "Folder Structure has only new files. Write one file tree in a ```text block with no signs. "
                    'If the change also edits or removes a file, use "File Changes".',
                    "Folder Structure",
                )
            return files
        return self.file_tree(doc, s)

    def file_tree(self, doc: Doc, s: Section) -> list[tuple[int, str]]:
        """The changed lines of one tree. A diff block has signs. A text block has only new files and no sign."""
        self.selected_folders(doc, s)
        name, lines = s.title.strip(), code_lines(doc, s, "diff")
        plain = code_lines(doc, s, "text") if name.lower() != "file changes" else []
        if plain and not lines and not any(re.match(r"[+!-](?!-)", l) for _, l in plain):
            return plain
        changed = [(n, l) for n, l in lines if CHANGED_FILE.match(l)]
        if all_new(lines):
            how = (
                'Name the part "### Folder Structure", and write the tree in a ```text block with no signs.'
                if name.lower() == "file changes"
                else "Write the tree in a ```text block with no signs."
            )
            self.add(
                doc,
                s.line,
                "warning",
                "FILE_CHANGES",
                f"each file is new, so the + signs tell nothing. {how}",
                f"{name}@{s.line}" if name.lower() == "files" else name,
            )
        if not changed:
            self.add(
                doc,
                s.line,
                "warning",
                "FILE_CHANGES",
                "no file has a sign. Write one file tree in a ```diff block: + is a new file, - is a removed file, ! is an edited file.",
                f"{name}@{s.line}" if name.lower() == "files" else name,
            )
        return changed

    def flows(self, doc: Doc, named: dict[str, Section | None]) -> None:
        """Each row of Flows has a part with its files, its call tree, its pseudocode and its test cases."""
        table = doc.find(r"flows")
        if not table:
            return

        def missing(line: int, message: str, subject: str) -> None:
            self.add(doc, line, "error", "FLOW_MISSING", message, subject)

        def wrong(line: int, message: str, subject: str) -> None:
            self.add(doc, line, "warning", "FLOW_PART", message, subject)

        cases = {c: line for c, (line, _) in self.spec.cases.items()}
        rows = parse_table(doc, table, *FLOW_COLUMNS) or []
        if not rows:
            missing(
                table.line,
                'Flows has no row. Add "| Flow | Trigger | Data in | Data out |", with one row for each flow.',
                "flows",
            )
        for n, row in rows:
            name = row["flow"].strip("*` ")
            if empty := [c for c in FLOW_COLUMNS if not row.get(c, "").strip()]:
                wrong(n, f'the flow "{name}" has no {" and no ".join(empty)}.', name)
            if FLOW_NUMBER.match(name):
                wrong(
                    n,
                    f'"{name}" has a number or the word "Flow". Its name is a verb and its object.',
                    name,
                )
            part = named.get(name.lower())
            if not part:
                missing(n, f'the flow "{name}" has no part. Add "## {name}".', name)
                continue
            children = {c.title.strip().lower(): c for c in doc.children(part) if c.level == 3}
            for want in [p for p in FLOW_PARTS if p not in FLOW_OPTIONAL]:
                s = children.get(want.lower())
                tested = want == "Test Cases"
                functions = want == "Implementation" and flow_functions(doc, part)  # a signature can be sufficient
                if not s or not (self.cases_in(s) if tested else functions or code_lines(doc, s)):
                    what = f"has no {'test case' if tested else 'code block'}" if s else "is not there"
                    missing((s or part).line, f'{name}: "### {want}" {what}.', f"{name} {want}")
            order = [c for c in children if c in {w.lower() for w in FLOW_PARTS}]
            if order != [w.lower() for w in FLOW_PARTS if w.lower() in order]:
                wrong(part.line, f"{name}: the order is {', '.join(FLOW_PARTS)}.", f"{name} order")
        for s in [s for s in doc.sections if s.level == 2 and s not in named.values()] if rows else ():
            if place := IN_FLOWS.get(s.title.strip().lower()):
                wrong(s.line, f'"{s.title}" is a second place for what the flows have. Move it to {place}.', s.title)
        data, starts = doc.find(r"data models?", (2,)), [s.line for s in named.values() if s]
        if data and starts and data.line > min(starts):
            wrong(data.line, "Data Models comes before the first flow, because the flows use its types.", data.title)
        for s in [s for s in doc.sections if s.level == 2 and s not in named.values()]:
            if flow_part(doc, s, "Call Tree"):
                wrong(s.line, f'the flow "{s.title}" has no row in Flows.', s.title)
        owned = {c for part in named.values() if (s := flow_part(doc, part, "Test Cases")) for c in self.cases_in(s)}
        lost = [c for c in cases if c not in owned]
        if rows and lost:
            wrong(
                cases[lost[0]],
                f'{", ".join(lost)}: no flow has {"this case" if len(lost) == 1 else "these cases"}. Put each one in "### Test Cases" of the flow that it tests.',
                "cases of no flow",
            )
        self.flow_code(doc, named)

    def flow_code(self, doc: Doc, named: dict[str, Section | None]) -> None:
        """The call tree has each function, a function has its code one time, and a criterion is a suffix."""
        known, owner = {c.id for c in self.spec.criteria}, {}  # the title of a function -> the flow with its code
        for part in filter(None, named.values()):
            tree = flow_part(doc, part, "Call Tree")
            calls = "\n".join(line for _, line in code_lines(doc, tree)) if tree else ""
            for s in flow_functions(doc, part):
                name = function_name(s.title)
                if tree and name and not re.search(rf"(?<!\w){re.escape(name)}(?!\w)", calls):
                    self.add(
                        doc,
                        s.line,
                        "warning",
                        "FLOW_PART",
                        f"the call tree of {part.title} does not have {name}. Show where the flow calls it.",
                        s.title,
                    )
                title = s.title.replace("`", "").strip().lower()
                first = owner.get(title)
                owner.setdefault(title, part)
                if first is part:
                    self.add(
                        doc,
                        s.line,
                        "warning",
                        "FLOW_PART",
                        f"{part.title} has the code of {name or s.title} two times. Remove one.",
                        f"{s.title} again",
                    )
                elif first:
                    self.add(
                        doc,
                        s.line,
                        "warning",
                        "FLOW_PART",
                        f'{first.title} has the code of {name or s.title}. Remove it here, and end its call in the call tree with "→ {first.title}".',
                        s.title,
                    )
        for part in filter(None, named.values()):
            tree = flow_part(doc, part, "Call Tree")
            # "→ Server" can also name another block of this call tree: "**Server:** from the request …"
            labels = re.findall(r"^\*\*(.+?):?\*\*", doc.body(tree), re.MULTILINE) if tree else []
            links = {*named, *(l.rstrip(":").lower() for l in labels)}
            for n in (n for n in range(part.line, part.end + 1) if n in doc.code):
                line = doc.lines[n - 1]
                if (m := FLOW_LINK.search(line)) and m.group(1).lower() not in links:
                    self.add(
                        doc,
                        n,
                        "warning",
                        "FLOW_PART",
                        f'"→ {m.group(1)}" names no flow of the table Flows, and no block of this call tree.',
                        m.group(1),
                    )
                text = m.group(1) if (m := COMMENT.search(line)) else ""
                start = re.match(r"\(?(\d+\.\d+)\)?(?=\s*,|$)", text)
                if start and start.group(1) in known and not text.startswith("("):
                    self.add(
                        doc,
                        n,
                        "warning",
                        "FLOW_PART",
                        f'the comment starts with the criterion {start.group(1)}. Write it as a suffix: "# <reason> ({start.group(1)})".',
                        f"prefix@{line.strip()[:40]}",
                    )
                ids = re.findall(ID, m.group(1)) if (m := CRIT_SUFFIX.search(text)) and known else []
                for cid in [i for i in ids if i not in known]:
                    self.add(doc, n, "warning", "FLOW_PART", f"the comment cites {cid}, which is not a criterion.", cid)

    def selected_folders(self, doc: Doc, area: Section) -> None:
        """The user selected the folders before the design. The tools have hidden folders and docs/. A restructure also
        shows the old folders, so there only a new file counts."""
        chosen, lines = self.selection(), code_lines(doc, area)
        selected = chosen.get("folders")
        if not selected:
            return

        def wrong(n: int, folder: str, subject: str) -> None:
            self.add(
                doc,
                n,
                "error",
                "FOLDER_NEW",
                f"the user did not select {folder}/. They selected: {', '.join(f + '/' for f in chosen.get('tree') or selected)}. "
                "Move its files, or ask the user and record the new tree with spec.py project.",
                subject,
            )

        lost = set()
        if not chosen.get("move"):
            for n, name in top_folders(lines):
                if name not in selected and name != "docs" and not name.startswith("."):
                    lost.add(name)
                    wrong(n, f"the top folder {name}", name)
        signs = any(CHANGED_FILE.match(line) for _, line in lines)
        for n, sign, path in tree_paths(lines) if chosen.get("tree") else ():
            folder = not_selected(path, chosen["tree"]) if sign == "+" or not signs else None
            if folder and folder.split("/")[0] not in lost and folder not in lost:
                lost.add(folder)
                wrong(n, folder, folder)

    def look(self, doc: Doc, system: Section | None) -> None:
        """A theme has a reason and its own values."""
        if not system:
            return
        decisions = doc.find(r"key (design )?decisions")
        rows = (parse_table(doc, decisions, "decision") if decisions else None) or []
        problems = []
        if not any(LOOK.search(row["decision"]) for _, row in rows):
            problems.append(
                'Key Decisions has no row "Look". Write the look, with the reason from the product and its users.'
            )
        if m := UNSET.search(doc.body(system)):
            problems.append(f"{m.group(0)} is not a value. Select it from the look in Key Decisions.")
        for problem in problems:
            self.add(doc, system.line, "warning", "UI_PART", f"Theme: {problem}", "theme")

    def error_forms(self, doc: Doc, errors: Section) -> None:
        """Each error of the interface says how it reaches the user."""
        rows = parse_table(doc, errors, "shown as")
        if rows is None and re.search(r"^\s*\|", doc.body(errors), re.MULTILINE):
            self.add(
                doc,
                errors.line,
                "warning",
                "UI_ERROR",
                f'{UI_ERRORS} has no column "Shown as". It says how each error reaches the user, for example "Toast".',
                "shown as",
            )
        for n, row in rows or []:
            if not ERROR_FORM.search(row["shown as"]):
                name = row.get("failure", "").strip("*` ")
                self.add(
                    doc,
                    n,
                    "warning",
                    "UI_ERROR",
                    f'{UI_ERRORS}: "Shown as" of "{name}" names no form. Use one of: inline message, banner, toast, dialog, error view, system notification, status line.',
                    name,
                )

    def untested_views(self, doc: Doc, tables: list[Section | None], tests: list[Section]) -> None:
        """Each text that a user sees in a view state or an error is in a case of the interface."""
        if not tests:
            return  # UI_PART reports it
        groups = [*tests, doc.find(re.escape(E2E_GROUP), (3,))]
        cases = " ".join(doc.body(s) for s in groups if s)
        for s in filter(None, tables):
            for n, row in parse_table(doc, s, "the user sees") or []:
                texts = ["".join(t).strip('" ') for t in QUOTED.findall(row["the user sees"])]
                for text in [t for t in texts if t] or [row.get("state", "").strip("`* ")]:
                    self.shown_text(doc, n, s.title, text, cases)

    def shown_text(self, doc: Doc, n: int, title: str, text: str, cases: str) -> None:
        """A text that the user sees is in a case. "Failed: <reason>" is there when a case has "Failed: too large"."""
        parts = [re.escape(p.strip(" .:…")) for p in re.split(r"<[^>]*>|\{[^}]*\}", text)]
        want = r"(?<!\w)" + ".*?".join(parts) + r"(?!\w)"
        if any(parts) and not re.search(want, cases, re.IGNORECASE):
            self.add(
                doc,
                n,
                "warning",
                "UI_CASE",
                f'{title}: no case of "{UI_TESTS}" has "{text}". Write a case that makes the user see it.',
                text,
            )

    def app_checks(self, doc: Doc, at: int, known: set[str]) -> None:
        """The cases that spec-e2e does in the running app. They do not replace a test case."""
        spec = self.spec
        skills = spec.state_value("verify_skills")  # None: a complete spec, or one from before this rule
        names = [Path(s).parent.name for s in skills or []]
        if names and not spec.checks:
            self.add(
                doc,
                at,
                "error",
                "VERIFY_MISSING",
                f'the repository has {", ".join(names)}, and the design has no case for the running app. Add "{VERIFY_GROUP}" with "- **V1**: <user flow> → <what the user sees> (1.1)".',
                "checks",
            )
        for case, (line, (skill, flow, expected, crits)) in spec.checks.items():
            ids = re.findall(ID, crits)
            unknown = [i for i in ids if i not in known]
            if not flow or not expected:
                self.add(
                    doc,
                    line,
                    "error",
                    "VERIFY_CASE",
                    f'{case} is not complete. Write "- **{case}**: <user flow> → <what the user sees> (<criteria>)".',
                    case,
                )
            elif known and (unknown or not ids):
                self.add(
                    doc,
                    line,
                    "error",
                    "VERIFY_CASE",
                    f"{case} covers {', '.join(unknown) or 'no criterion'}. Name criteria that exist.",
                    case,
                )
            elif not skill or skills is not None and skill not in names:
                self.add(
                    doc,
                    line,
                    "error",
                    "VERIFY_CASE",
                    f"{case} uses {skill or 'no skill'}. Name a skill of the repository in the line above the list: {', '.join(names) or 'there is none'}.",
                    case,
                )
            elif VAGUE_RESULT.match(expected.strip("`* ")):
                self.add(
                    doc,
                    line,
                    "warning",
                    "CASE_VAGUE",
                    f'{case}: "{expected}" is not an expected result. Write what the user sees.',
                    case,
                )

    # --- tasks
    def tasks(self, doc: Doc) -> None:
        spec = self.spec
        tasks = spec.tasks
        area = doc.find(r"tasks|implementation tasks", (2,))
        at = area.line if area else 1
        if not tasks:
            self.add(doc, at, "error", "TASK_FORMAT", 'no task. Use "### 1. <behavior>".', "tasks")
        known = {c.id for c in spec.criteria}
        for n, line in doc.prose():
            if re.match(r"### (Task )?\d+ ", line):
                self.add(
                    doc,
                    n,
                    "error",
                    "TASK_FORMAT",
                    f'"{line.strip()[:50]}" has no period after the number. Use "### 1. <behavior>".',
                    line.strip()[:20],
                )
            if re.match(r"\s*- \[.\]\*? \d+(\.\d+)?\*? [^.]", line) and not re.match(
                r"\s*- \[.\]\*? \d+(\.\d+\*?|\.)\s", line
            ):
                self.add(
                    doc,
                    n,
                    "error",
                    "TASK_FORMAT",
                    f'"{line.strip()[:50]}" has no period after the number. Use "- [ ] 1. <behavior>".',
                    line.strip()[:20],
                )
        numbers: dict[str, int] = {}
        for t in tasks:
            if t.id in numbers:
                self.add(doc, t.line, "error", "TASK_FORMAT", f"task {t.id} is already on line {numbers[t.id]}.", t.id)
            numbers.setdefault(t.id, t.line)
        _, json_line, data, json_error = graph_json(doc)
        allowed = {"kind", "design", "files", "verify", "start", "checks"}  # the waves give the order
        details = data.get("details", {}) if isinstance(data, dict) else {}
        for tid, info in details.items() if isinstance(details, dict) else []:
            if tid not in numbers:
                self.add(
                    doc,
                    json_line,
                    "error",
                    "TASK_REF",
                    f'"details" has task {tid}, which tasks.md does not have.',
                    f"details {tid}",
                )
            extra = sorted(set(info) - allowed) if isinstance(info, dict) else []
            if extra:
                self.add(
                    doc,
                    json_line,
                    "error",
                    "TASK_FIELD",
                    f"the details of task {tid} have unknown keys: {', '.join(extra)}. The keys are {', '.join(sorted(allowed))}.",
                    f"details {tid}",
                )
        for t in tasks:
            if t.heading and not t.subtasks:
                self.add(
                    doc,
                    t.line,
                    "error",
                    "TASK_FORMAT",
                    f'task {t.id} has no checkbox. Add its steps: "- [ ] {t.id}.1 Write failing tests (TC-1)".',
                    t.id,
                )
            steps = {sid: title for sid, title, _ in t.subtasks}

            def may_skip(i: str) -> bool:
                return i.startswith("P") or i in spec.large_cases

            wrong = [
                sid
                for sid in t.optional_steps
                if not (ids := re.findall(r"\b(?:TC-\d+|P\d+)\b", steps[sid])) or not all(map(may_skip, ids))
            ]
            if t.optional or wrong:
                self.add(
                    doc,
                    t.line,
                    "error",
                    "TASK_FORMAT",
                    f'{"task " + t.id if t.optional else "step " + wrong[0]} is optional. Only a step of property tests or end-to-end tests can be optional: "- [ ] {t.id}.3* Write property tests (P1)".',
                    f"optional {t.id}",
                )
            e2e = self.kind(t, None) == "e2e"
            if self.kind(t, None) != "verify-app" and (
                early := [i for i in re.findall(r"\bV\d+\b", " ".join(steps.values())) if i in spec.checks]
            ):
                self.add(
                    doc,
                    t.line,
                    "error",
                    "TASK_FORMAT",
                    f"task {t.id} names {', '.join(early)}. Put the cases of {VERIFY_GROUP} in the verify-app task after the final task.",
                    f"checks {t.id}",
                )
            for sid, title, n in t.subtasks:
                large = [i for i in re.findall(r"\bTC-\d+\b", title) if i in spec.large_cases]
                if large and not e2e:
                    self.add(
                        doc,
                        n,
                        "error",
                        "TASK_FORMAT",
                        f"step {sid} names {', '.join(large)}, which use a large seam. Put end-to-end cases in the e2e task before the final task.",
                        f"large {sid}",
                    )
                elif e2e and sid not in t.optional_steps:
                    self.add(
                        doc,
                        n,
                        "error",
                        "TASK_FORMAT",
                        f'step {sid} of the e2e task is required. End-to-end tests are optional: "- [ ] {sid}* Write end-to-end tests (TC-9)".',
                        f"large {sid}",
                    )
            for n, key in (t.loose if details else [])[:1]:
                self.add(
                    doc,
                    n,
                    "warning",
                    "LAYOUT",
                    f'task {t.id} has "_{key.capitalize()}_" in the text. Move it to "details" in the JSON block. The scripts read "details" first.',
                    f"loose {t.id}",
                )
            for a in t.acceptance:
                if len(re.findall(r"[.!?](?:\s+(?=[A-Z])|$)", a.strip())) > 1:
                    self.add(
                        doc,
                        t.line,
                        "warning",
                        "LAYOUT",
                        f"the acceptance of task {t.id} has more than one sentence. Write one sentence.",
                        f"acceptance {t.id}",
                    )
        last = final_task(tasks)
        code_ids = [int(t.id) for t in tasks if not self.only_tests(t) and self.kind(t, last) == "behavior"]
        starters = [t for t in tasks if t.start]
        for t in starters[1:]:
            self.add(
                doc,
                t.line,
                "error",
                "TASK_FIELD",
                f"task {t.id} has a start command, and task {starters[0].id} has one too. Use one command for all services.",
                t.id,
            )
        compose = [t for t in tasks if any(COMPOSE.search(f) for f in t.files)]
        if compose and not starters and not spec.state_value("start_command"):
            t = compose[0]
            self.add(
                doc,
                t.line,
                "warning",
                "START_MISSING",
                f'task {t.id} makes a service file, and no task gives the start command. Add "start" to its details, for example "docker compose up -d --wait db".',
                t.id,
            )
        covered: set[str] = set()
        for t in tasks:
            kind = self.kind(t, last)
            self.task_fields(doc, t, kind)
            if re.search(r"\ball\b", t.fields.get("requirements", "") + t.fields.get("bugfix", ""), re.IGNORECASE):
                self.add(
                    doc,
                    t.line,
                    "error",
                    "REQ_ALL",
                    f'task {t.id} cites "All". Name each criterion, so that a gap is visible.',
                    t.id,
                )
            unknown = [i for i in t.requirements if i not in known]
            if unknown and known:
                self.add(
                    doc,
                    t.line,
                    "error",
                    "TASK_REF",
                    f"task {t.id} cites criteria that do not exist: {', '.join(dict.fromkeys(unknown))}.",
                    t.id,
                )
            if kind not in (
                "setup",
                "e2e",
                "verify-skill",
                "verify-app",
            ):  # a setup task has no behavior, the e2e steps are optional, and the last two have no code
                covered |= set(t.requirements)
            self.task_slice(doc, t, kind, code_ids)
            if t.start and kind != "setup":
                self.add(
                    doc,
                    t.line,
                    "error",
                    "TASK_FIELD",
                    f"task {t.id} has a start command, but it is a {kind} task. Only the setup task that makes the service gives it.",
                    t.id,
                )
            start = spec.state_value("start_command") or (starters[0].start if starters else "")
            if start and start in t.verify:
                self.add(
                    doc,
                    t.line,
                    "warning",
                    "VERIFY_START",
                    f"task {t.id} runs the start command in _Verify_. spec.py runs `{start}` before each verify command. Remove it.",
                    t.id,
                )
            if kind != "setup" and (len(t.files) > 5 or len(t.acceptance) > 3):
                self.add(
                    doc,
                    t.line,
                    "warning",
                    "TASK_SIZE",
                    f"task {t.id} has {len(t.files)} files and {len(t.acceptance)} acceptance points. The limits are 5 and 3. Divide it.",
                    t.id,
                )
            if kind == "behavior" and (STEP_TITLE.match(t.title) or re.search(r"\band\b", t.title)):
                self.add(
                    doc,
                    t.line,
                    "warning",
                    "TASK_TITLE",
                    f'task {t.id}: "{t.title[:60]}" is a step or has two behaviors. Name one behavior that a user can observe.',
                    t.id,
                )
        if tasks:
            for c in spec.criteria:
                if c.id not in covered:
                    self.add(doc, at, "error", "CRIT_UNCOVERED", f"no task covers criterion {c.id}.", c.id)
        self.graph(doc, tasks)
        if json_error and any(t.heading for t in tasks):
            return  # GRAPH_JSON reports the cause. The other checks need the details.
        self.design_links(doc, tasks, at)
        self.verify_task(doc, tasks, last)
        if last and (self.kind(last, None) != "final" or last.fields.get("kind", "").lower() != "final"):
            self.add(
                doc,
                last.line,
                "error",
                "LAST_TASK",
                f"the last task ({last.id}) must have the kind final. It runs the full test suite and the blast-radius checks.",
                last.id,
            )
        elif last:
            self.check_commands(doc, tasks, last, details if isinstance(details, dict) else {})
            fulls = spec.state_value("test_commands")
            if fulls is None:  # an older state
                fulls = [spec.state_value("test_command")] if spec.state_value("test_command") else []
            absent = [f for f in fulls if f not in last.verify]
            if absent:
                self.add(
                    doc,
                    last.line,
                    "error",
                    "LAST_TASK",
                    f"task {last.id} must verify with each full test command: {', '.join(f'`{f}`' for f in absent)}.",
                    last.id,
                )
            if spec.proof and not set(spec.proof) & set(re.findall(r"TC-\d+", last.fields.get("design", ""))):
                self.add(
                    doc,
                    last.line,
                    "error",
                    "LAST_TASK",
                    f"task {last.id} must name the blast-radius proof in _Design_: {', '.join(spec.proof)}.",
                    last.id,
                )

    def verify_task(self, doc: Doc, tasks: list[Task], last: Task | None) -> None:
        """One verify-app task comes directly after the final task, in the last wave. In a new project, the task that
        creates the verify skill comes between them."""
        spec = self.spec
        self.skill_task(doc, tasks, last)
        own = [t for t in tasks if self.kind(t, None) == "verify-app"]
        if not own:
            if last and (spec.checks or spec.state_value("verify_skills")):
                self.add(
                    doc,
                    last.line,
                    "error",
                    "VERIFY_MISSING",
                    f"no task drives the running app. Add a task with the kind verify-app after task {last.id}, for the cases of {VERIFY_GROUP}.",
                    "verify-app",
                )
            return
        t = own[0]
        waves = [ids for _, ids in parse_graph(doc)[2] or []]
        if (
            len(own) > 1
            or t is not tasks[-1]
            or waves
            and t.id in {i for ids in waves[:-1] for i in ids}
            or waves
            and len(waves[-1]) > 1
        ):
            self.add(
                doc,
                t.line,
                "error",
                "LAST_TASK",
                f"task {t.id} is a verify-app task. Write one such task, directly after the final task and alone in the last wave.",
                t.id,
            )

    def skill_task(self, doc: Doc, tasks: list[Task], last: Task | None) -> None:
        folder = (self.spec.state_value("project") or {}).get("verify")
        own = [t for t in tasks if self.kind(t, None) == "verify-skill"]
        if folder and not own and last:
            self.add(
                doc,
                last.line,
                "error",
                "VERIFY_MISSING",
                f"the user wants {folder}, and no task creates it. Add a task with the kind verify-skill after task {last.id}.",
                "verify-skill",
            )
        if not own:
            return
        t, waves = own[0], [ids for _, ids in parse_graph(doc)[2] or []]
        if len(own) > 1 or len(tasks) < 3 or tasks[-2] is not t or waves and waves[-2:-1] != [[t.id]]:
            self.add(
                doc,
                t.line,
                "error",
                "LAST_TASK",
                f"task {t.id} is a verify-skill task. Write one such task, between the final task and the verify-app task, and alone in its wave.",
                t.id,
            )
        elif self.spec.state_value("workflow") and not folder:
            self.add(
                doc,
                t.line,
                "error",
                "TASK_FIELD",
                f"task {t.id} creates a verify skill, but the user did not ask for one. Remove the task.",
                t.id,
            )
        elif folder and any(not f.startswith(f"{folder}/") for f in t.files):
            self.add(doc, t.line, "error", "TASK_FIELD", f"task {t.id} must name only files in {folder}/.", t.id)

    @staticmethod
    def kind(t: Task, last: Task | None) -> str:
        k = t.fields.get("kind", "").lower()
        if k in KINDS:
            return k
        return "final" if t is last and FULL_RUN_TITLE.search(t.title) else "behavior"

    @staticmethod
    def only_tests(t: Task) -> bool:
        if t.files:
            return all(TEST_FILE.search(f) for f in t.files)
        return bool(re.match(r"(write|add|create)\b.*\btests?\b", t.title, re.IGNORECASE))

    def task_fields(self, doc: Doc, t: Task, kind: str) -> None:
        missing = [] if t.acceptance else ["Acceptance"]
        if t.heading and graph_json(doc)[3]:
            return  # GRAPH_JSON reports the cause
        need = ["requirements", "files", "verify"]
        if kind == "final":
            need.remove("requirements")
            need.remove("files")
        if kind == "verify-skill":
            need = ["files"]
            if t.verify:
                self.add(
                    doc,
                    t.line,
                    "error",
                    "TASK_FIELD",
                    f"task {t.id} is a verify-skill task, but it has a verify command. spec.py lints the skill. Remove the command.",
                    t.id,
                )
        if kind == "verify-app":
            need = ["requirements"]
            cases = re.findall(r"\b(?:TC-\d+|P\d+)\b", " ".join(title for _, title, _ in t.subtasks))
            outside = [f for f in t.files if not re.search(r"(^|/)verify-[^/]+/features/", f)]
            problem = (
                "has a verify command. spec-e2e drives the app, and spec.py checks its report. Remove the command"
                if t.verify
                else f"names {', '.join(cases)}. Those cases are tests. Name the cases of {VERIFY_GROUP}, such as V1"
                if cases
                else f"names no case of {VERIFY_GROUP}. Name each one in its step, such as (V1)"
                if not re.search(r"\bV\d+\b", t.fields.get("design", ""))
                else f"declares {', '.join(outside)}. It can change only feature files of the verify skill"
                if outside
                else ""
            )
            if problem:
                self.add(
                    doc, t.line, "error", "TASK_FIELD", f"task {t.id} is a verify-app task, but it {problem}.", t.id
                )
        if kind == "setup":
            need.remove("requirements")
            cases = re.findall(r"\b(?:TC-\d+|P\d+)\b", t.text + " " + t.fields.get("design", ""))
            if cases:
                self.add(
                    doc,
                    t.line,
                    "error",
                    "TASK_FIELD",
                    f"task {t.id} is a setup task, but it names {', '.join(dict.fromkeys(cases))}. A test case belongs in a behavior or guard task.",
                    t.id,
                )
        have = dict(t.fields)
        if "bugfix" in have:
            have["requirements"] = have["bugfix"]
        missing += [f"_{k[0].upper() + k[1:]}_" for k in need if not have.get(k, "").strip()]
        if missing:
            self.add(doc, t.line, "error", "TASK_FIELD", f"task {t.id} does not have: {', '.join(missing)}.", t.id)
        if t.fields.get("kind") and t.fields["kind"].lower() not in KINDS:
            self.add(
                doc,
                t.line,
                "error",
                "TASK_FIELD",
                f'task {t.id}: kind "{t.fields["kind"]}" is not {", ".join(KINDS[:-1])} or {KINDS[-1]}.',
                t.id,
            )

    def task_slice(self, doc: Doc, t: Task, kind: str, code_ids: list[int]) -> None:
        if kind != "behavior":
            return
        if self.only_tests(t):
            late = " after all the code" if code_ids and int(t.id) > max(code_ids) else ""
            self.add(
                doc,
                t.line,
                "error",
                "TEST_SLICE",
                f"task {t.id} has only tests{late}. Put each test in the slice that makes it pass. Use _Kind: guard_ for a test that passes before the change.",
                t.id,
            )
            return
        has_test = any(TEST_FILE.search(f) for f in t.files) if t.files else bool(TEST_WORD.search(t.text))
        if not has_test:
            self.add(
                doc,
                t.line,
                "error",
                "TEST_SLICE",
                f"task {t.id} has code and no test. Start the slice with a failing test.",
                t.id,
            )
        elif t.subtasks and not TEST_WORD.search(t.subtasks[0][1]):
            self.add(
                doc,
                t.subtasks[0][2],
                "warning",
                "TEST_FIRST",
                f'task {t.id} starts with "{t.subtasks[0][1][:50]}". Put the failing test first.',
                t.id,
            )

    def design_links(self, doc: Doc, tasks: list[Task], at: int) -> None:
        spec = self.spec
        design = spec.docs.get("design")
        if not design or not tasks:
            return
        used: set[str] = set()
        doc_flows = flows(design)
        for t in tasks:
            refs = t.fields.get("design", "")
            for ref in filter(None, (r.strip(" `") for r in re.split(r"[;,]", refs))):
                check = r"|V\d+" if self.kind(t, None) == "verify-app" else ""
                if re.fullmatch(rf"TC-\d+|P\d+|S\d+{check}", ref):
                    used.add(ref)
                    if not any(ref in x for x in (spec.cases, spec.properties, spec.seams, spec.checks)):
                        self.add(
                            doc,
                            t.line,
                            "error",
                            "TASK_REF",
                            f"task {t.id} names {ref}, which design.md does not have.",
                            t.id,
                        )
                elif ref.lower() in {p.lower() for p in FLOW_PARTS[:-1]} and doc_flows:
                    self.add(
                        doc,
                        t.line,
                        "error",
                        "TASK_REF",
                        f'task {t.id} names "{ref}", and each flow has that part. Name the flow or the function.',
                        t.id,
                    )
                elif not (section := match_section(design, ref)):
                    self.add(
                        doc,
                        t.line,
                        "error",
                        "TASK_REF",
                        f'task {t.id} names the design part "{ref}", which is not a heading in design.md.',
                        t.id,
                    )
                elif section.title.lower() in WIDE_PARTS:
                    self.add(
                        doc,
                        t.line,
                        "warning",
                        "TASK_WIDE",
                        f'task {t.id} names "{section.title}". The implementer then gets all of it. Name its test cases and properties by ID instead.',
                        f"{t.id} {section.title}",
                    )
            used |= {f"P{n}" for n in re.findall(r"\bProperty (\d+)", t.text)}
        for case in spec.cases:
            if case not in used:
                self.add(doc, at, "error", "CASE_UNUSED", f"no task implements the test case {case}.", case)
        for case in (
            spec.checks if any(self.kind(t, None) == "verify-app" for t in tasks) else ()
        ):  # with no such task, VERIFY_MISSING reports it
            if case not in used:
                self.add(doc, at, "error", "CASE_UNUSED", f"the verify-app task does not name the case {case}.", case)
        for pid in spec.properties:
            if pid not in used:
                self.add(doc, at, "error", "CASE_UNUSED", f"no task implements the property {pid}.", pid)
        owners = [
            t
            for t in tasks
            if t is not final_task(tasks) and set(spec.proof) & set(re.findall(r"TC-\d+", t.fields.get("design", "")))
        ]
        if design.find(r"blast radius") and not owners:
            self.add(
                doc,
                at,
                "error",
                "FACT_TASK",
                "no task before the last one implements the blast-radius proof. Add a task that proves the safety fact with code that runs.",
                "fact",
            )

    def graph(self, doc: Doc, tasks: list[Task]) -> None:
        s, start, waves, error = parse_graph(doc)
        if not s:
            self.add(
                doc, 1, "error", "GRAPH_MISSING", 'no "Task Dependency Graph" section. The waves need it.', "graph"
            )
            return
        if waves is None:
            self.add(doc, start, "error", "GRAPH_JSON", f"the Task Dependency Graph {error}.", "graph")
            return
        valid = {t.id for t in tasks} | {sid for t in tasks for sid, _, _ in t.subtasks}
        by_id = {t.id: t for t in tasks}
        wave_of: dict[str, int] = {}
        for index, (wid, entries) in enumerate(waves):
            line = next(
                (n for n in range(start, s.end + 1) if re.search(rf'"id"\s*:\s*{wid}\b', doc.lines[n - 1])), start
            )
            for e in entries:
                at = next(
                    (n for n in range(line, s.end + 1) if json.dumps(e, ensure_ascii=False) in doc.lines[n - 1]), line
                )
                short = e if len(e) <= 24 else e[:20].rstrip() + "…"
                if e in valid:
                    if "." in e and by_id[e.split(".")[0]].fields.get("verify"):
                        self.add(
                            doc,
                            at,
                            "error",
                            "GRAPH_ID",
                            f'wave {wid} entry "{e}" is a subtask. One run does the full slice. Use "{e.split(".")[0]}".',
                            e,
                        )
                    if e in wave_of:
                        self.add(doc, at, "error", "GRAPH_COVER", f"task {e} is in two waves.", e)
                    wave_of[e] = index
                    continue
                m = re.match(r"(\d+(?:\.\d+)?)", e)
                if m and m.group(1) in valid:
                    wave_of[m.group(1)] = index
                    self.add(
                        doc,
                        at,
                        "error",
                        "GRAPH_ID",
                        f'wave {wid} entry "{short}" is not a task ID. Use "{m.group(1)}".',
                        e,
                    )
                else:
                    self.add(doc, at, "error", "GRAPH_ID", f'wave {wid} entry "{short}" is not a task in this file.', e)
        for t in tasks:
            subs = [sid for sid, _, _ in t.subtasks]
            if t.id not in wave_of:
                absent = [x for x in subs if x not in wave_of]
                if not subs or absent:
                    self.add(
                        doc,
                        t.line,
                        "error",
                        "GRAPH_COVER",
                        f"no wave has {'task ' + t.id if not subs or len(absent) == len(subs) else ', '.join(absent)}.",
                        t.id,
                    )
        for wid, entries in waves:
            parents = dict.fromkeys(e.split(".")[0] for e in entries if e in valid)
            group = [by_id[e] for e in parents if e in by_id]
            for i, a in enumerate(group):
                for b in group[i + 1 :]:
                    same = sorted(set(a.files) & set(b.files))
                    if same:
                        self.add(
                            doc,
                            b.line,
                            "error",
                            "WAVE_FILE",
                            f"tasks {a.id} and {b.id} are both in wave {wid} and edit {', '.join(same)}. Move one to a later wave.",
                            b.id,
                        )


def overlap(a: str, b: str) -> float:
    stop = {
        "when",
        "then",
        "the",
        "a",
        "an",
        "is",
        "its",
        "of",
        "to",
        "system",
        "shall",
        "continue",
        "where",
        "as",
        "or",
        "and",
        "on",
    }
    wa, wb = ({w for w in re.findall(r"[a-z0-9.$]+", t.lower()) if w not in stop} for t in (a, b))
    return len(wa & wb) / max(1, len(wa | wb))


def match_sections(doc: Doc, ref: str) -> list[Section]:
    """The headings that a _Design_ reference names. Backticks and case do not matter. Two flows can each have
    a Blast Radius: then the reference names the two."""
    want = ref.replace("`", "").strip().lower()
    heads = [(s, s.title.replace("`", "").strip().lower()) for s in doc.sections if s.level > 1]
    return [s for s, t in heads if t == want] or ([s for s, t in heads if want in t][:1] if len(want) > 2 else [])


def match_section(doc: Doc, ref: str) -> Section | None:
    return next(iter(match_sections(doc, ref)), None)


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
    n = {s: sum(f.severity == s for f in found) for s in ("error", "warning", "info")}
    print(f"errors={n['error']} warnings={n['warning']} info={n['info']}", file=sys.stderr)
    return 1 if n["error"] else 0


if __name__ == "__main__":
    with contextlib.suppress(AttributeError, ValueError):  # "| head" must not cause a traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())

#!/usr/bin/env python3
"""Own the state of each spec in .specs/<name>/.flow/. This script is the only writer of state.json.

The spec folder holds only the artifacts. .flow/ holds the working files of an open run. It is deleted when the run is done.

A gate ends a run. Each command reads its input from files and writes its result to files.
Run `spec.py <command> --help` for the arguments.
"""

from __future__ import annotations

import argparse
import contextlib
import difflib
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collections.abc import Collection

import spec_lint

SKILL = Path(__file__).resolve().parents[1]
PHASE_DIR = SKILL / "phases"
ADR_SKILL = SKILL.parent / "spec-adr" / "SKILL.md"
STEERING_SKILL = SKILL.parent / "spec-steering" / "SKILL.md"
VERIFY_GUIDE = SKILL.parent / "spec-setup" / "verify.md"
PROPOSALS = "checks.md"  # what spec-steering leaves to a tool or a test, in the folder of a new project
CHECK_FILE = "check_file.py"  # the hook of this skill. The setup task that has it adds the tools
CHECKS_GUIDE = SKILL / "checks" / "guide.md"  # the settings and the hooks of the lint, format and type tools
BAD_REPORT = (ValueError, KeyError, TypeError, AssertionError)  # a report that does not have its form
TOOL = f"python3 {Path(__file__).resolve()}"
FLOWS = {
    "requirements-first": ["requirements", "design", "tasks", "execute", "review"],
    "design-first": ["design", "requirements", "tasks", "execute", "review"],
    "bugfix": ["diagnose", "plan", "execute", "review"],
    "quick": ["plan", "execute", "review"],
}
DOCUMENTS = {  # the documents of each workflow, in order. The phase "plan" writes all three with one gate
    "requirements-first": ["requirements", "design", "tasks"],
    "design-first": ["design", "requirements", "tasks"],
    "bugfix": ["bugfix", "design", "tasks"],
    "quick": ["requirements", "design", "tasks"],
}
PLAN_PHASES = ("tasks", "plan", "sync", "execute")  # the user can choose the mode and the optional tests
SCHEMA = 3  # the version of state.json. An open spec of another version starts again
APPROACH_PHASES = ("design", "plan")  # the user selects the approach and its stack before these documents
UNDERSTAND = {  # the phase file that has the first interview of each workflow
    "requirements-first": "requirements",
    "design-first": "approach",
    "bugfix": "diagnose",
    "quick": "requirements",
}
FIELDS = ("Outcome", "User", "Why now", "Success criteria", "Constraint", "Out of scope")  # what the user confirms
BUG_FIELDS = ("Wrong result", "Correct result", "Where", "Since")
FOCUS = {  # what one spec-explorer looks for. True: it is technical, so it waits until the requirements are clear
    "behavior": False,
    "history": False,
    "domain": False,
    "architecture": True,
    "stack": True,
}
EXPLORERS = 3  # the most explorers at the same time
ROUTES = {  # the skills next to this one. A user can install spec alone, so route checks the file
    "STACK": SKILL.parent / "tech-stack" / "SKILL.md",
    "APPROACHES": SKILL.parent / "design-approaches" / "SKILL.md",
    "SECURITY": SKILL.parent / "app-security" / "SKILL.md",
    "DEVSECOPS": SKILL.parent / "devsecops" / "SKILL.md",
}
COMPANIONS = {  # the skills that make something for the repository of the user. Each one can be absent
    "standards": STEERING_SKILL,
    "verify": VERIFY_GUIDE,
    "design-approach": ADR_SKILL,
}
ASKED_FIRST = ("standards", "verify")  # the user gets these offers before the design
SCANS = "scans"  # the agent decides if this offer applies, so nothing waits for its answer
GIVES = {  # what a companion skill gives, for the offer or the recommendation
    "standards": "spec-steering writes the coding standards that each agent obeys",
    "verify": "spec-setup writes a skill that starts the app and uses it as a user does, at the end of each spec",
    "design-approach": "spec-adr records the decisions, so that the next spec follows them",
    SCANS: "scanners for secrets, code and packages. Only for accounts, payments, private data or a CI file",
}
OFFERS = ".specs/offers.json"  # the answers of the user that hold for the repository, so that no later spec asks again
DIFF_LINES = 200  # of the gate of a sync. The file has the rest
TIME_LIMIT = 15  # minutes for one command. "spec.py set" changes it for a slow build
MOVES = ("all", "modules", "none")  # a new design approach moves all code now, one module at a time, or nothing
LEASE = timedelta(minutes=30)
MAX_ATTEMPTS = 3
AUTO_REWORK = 1  # automatic rework rounds for proven blockers
EXTRACT_CHARS = 6000  # about 1,500 tokens
CHAIN_MAX = 3  # tasks in one subagent in parallel mode
SERIAL_MAX = 5  # tasks in one subagent in serial mode, so that its context stays small
MODES = ("parallel", "serial", "single")
BATCH = {"serial": SERIAL_MAX, "single": None}  # tasks in one implementer. None: no limit
WORK = ".flow"
ARTIFACTS = ("requirements", "bugfix", "design", "tasks")  # the only files that stay
AFTER_TESTS = ("final", "verify-app")  # these tasks have no code, and they run again after each change
AT_END = ("e2e", "verify-skill", *AFTER_TESTS)  # each one runs alone, after the tasks with code
VERIFY_FOLDER = re.compile(r"\.(claude|agents|github)/skills/verify-[a-z0-9]+(-[a-z0-9]+)*")
MARK = {"pending": " ", "queued": "~", "red": "-", "failed": "-", "blocked": "-", "done": "x"}
NO_COMMAND = (126, 127)  # the shell did not find the command, or cannot run it
PROBED = ("confirmed", "false", "not tested")  # the results of a hypothesis


class Stop(Exception):
    """A message for the caller and an exit code."""

    def __init__(self, message: str, code: int = 1):
        super().__init__(message)
        self.code = code


FIX_PART = re.compile(r"fix implementation|root cause", re.IGNORECASE)


def now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def stamp(t: datetime) -> str:
    return t.isoformat().replace("+00:00", "Z")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def text_digest(kind: str, text: str) -> str:
    if kind == "tasks":  # the checkboxes are a view of the state
        text = re.sub(r"^(\s*- )\[.\]", r"\1[ ]", text, flags=re.MULTILINE)
    return sha(text)


def repo_root() -> Path:
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    return Path(r.stdout.strip()) if r.returncode == 0 else Path.cwd()


class Store:
    """The artifacts of one spec, and its working files in .flow/."""

    def __init__(self, root: Path, name: str):
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            raise Stop(
                f'"{name}" is not a correct name. Use lowercase words with hyphens, for example "book-holds".', 2
            )
        self.root, self.name = root, name
        self.dir = root / ".specs" / name
        self.work = self.dir / WORK  # deleted when the run is done
        self.path = self.work / "state.json"

    @contextlib.contextmanager
    def edit(self):
        """Read, change and write the state with a lock, because implementers run in parallel."""
        with open(self.work / ".lock", "w") as lock:
            with contextlib.suppress(ImportError):
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX)
            state = self.load()
            yield state
            if state.get("lease"):
                state["lease"]["expires"] = stamp(now() + LEASE)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            tmp.replace(self.path)

    def load(self) -> dict:
        if not self.path.is_file():
            raise Stop(f"there is no spec {self.name} in {self.root / '.specs'}.", 2)
        state = json.loads(self.path.read_text(encoding="utf-8"))
        if state.get("schema") != SCHEMA:
            raise Stop(
                f"{self.rel(self.path)} has another schema than {SCHEMA}. Start the spec again: delete {self.rel(self.work)}, "
                f"and run spec.py new {self.name}. The documents stay.",
                2,
            )
        return state

    def rel(self, path: Path) -> str:
        return os.path.relpath(path, self.root)

    def artifact(self, kind: str) -> Path:
        return (self.dir if kind in ARTIFACTS else self.work) / f"{kind}.md"

    def digest(self, kind: str) -> str | None:
        p = self.artifact(kind)
        if not p.is_file():
            return None
        return text_digest(kind, p.read_text(encoding="utf-8"))

    def spec(self) -> spec_lint.Spec:
        return spec_lint.Spec(self.dir)


# --- phases and artifacts


def order(state: dict) -> list[str]:
    """Artifacts in the order of the workflow."""
    return DOCUMENTS[state["workflow"]]


def outputs(state: dict, phase: str) -> list[str]:
    if phase == "plan":
        return order(state)
    if phase == "sync":
        return state["sync"]["kinds"]
    if phase == "requirements" and state["workflow"] == "design-first":
        return ["requirements", "design"]  # this phase writes the criterion IDs into the design
    return [phase] if phase in order(state) else []


def inputs(state: dict, phase: str) -> list[str]:
    """The approved documents that come before this phase."""
    if phase not in order(state):
        return []
    return [a for a in order(state)[: order(state).index(phase)] if a not in outputs(state, phase)]


def step(state: dict) -> str:
    """The step inside a phase: understand, approach, project, restructure, companions or work. A spec that sync opened
    again has no such keys. Only a new project has the key "project". Only a repository with code that gets another
    design approach has the key "restructure". "wait" has the companion skills that the user wants before the design."""
    if state.get("understanding", True) is None:
        return "understand"
    if state["phase"] in APPROACH_PHASES:
        if state.get("approach", True) is None:
            return "approach"
        if state.get("project", True) is None:
            return "project"
        if "folders" not in state.get("restructure", {"folders": []}):
            return "restructure"
        if state.get("wait"):
            return "companions"
    return "work"


OPEN_STEP = {
    "understand": "the user did not confirm your understanding",
    "approach": "the approach has no answer",
    "project": "the design approach and the folders of the new project have no answer",
    "restructure": "the new design approach has no answer",
    "companions": "the design waits for a skill that the user wants",
}


def notes(store: Store) -> list[Path]:
    """The files of the explorers, and the diagnosis of a bug."""
    found = [store.work / "exploration" / f"{k}.md" for k in FOCUS] + [
        store.artifact("options"),
        store.artifact("diagnosis"),
    ]
    return [f for f in found if f.is_file()]


def known(store: Store, *more: Path) -> list[Path]:
    """What a reader needs before the documents exist: the request, the answers and the notes."""
    return [f for f in (store.work / "request.md", store.artifact("interview"), *notes(store), *more) if f.is_file()]


def drift(store: Store, state: dict, skip: Collection[str] = ()) -> list[str]:
    """Approved files that changed after the approval."""
    return [
        k
        for k, a in state["artifacts"].items()
        if a.get("approved") and not a.get("stale") and k not in skip and store.digest(k) != a["sha256"]
    ]


def need_no_drift(store: Store, state: dict, skip: Collection[str] = ()) -> None:
    changed = drift(store, state, skip)
    if changed:
        raise Stop(
            f"CHANGED {', '.join(c + '.md' for c in changed)} after the approval.\nRUN /sdd:spec sync {store.name}", 4
        )


def need_decisions(store: Store, state: dict, quote: str) -> None:
    """Each blocker needs a decision of the user. Each other finding goes to later work with no question."""
    rv = state.get("review") or {}
    if state["phase"] != "review" or rv.get("stage") != "shown":
        return
    if open_ := [f["id"] for f in rv["findings"] if is_blocker(f) and not f.get("decision")]:
        raise Stop(f"decide each blocker first ({', '.join(open_)}): spec.py decide {store.name} …", 2)
    settle_later(store, state)


def advance(state: dict) -> None:
    flow = FLOWS[state["workflow"]]
    if state["phase"] == "sync":
        state["phase"], state["status"] = state.pop("sync")["resume"], "running"
    else:
        i = flow.index(state["phase"]) + 1
        state["phase"], state["status"] = (flow[i], "running") if i < len(flow) else ("done", "done")
    state["lease"] = None


def record(store: Store, state: dict, result: str, **extra) -> None:
    """Write the result of this run to a file, for a later orchestrator."""
    run = (state.get("lease") or {}).get("run") or f"r{len(state['runs']) + 1}"
    path = store.work / "reports" / f"{run}.json"
    path.parent.mkdir(exist_ok=True)
    body = {"run": run, "phase": state["phase"], "result": result, "at": stamp(now()), **extra}
    path.write_text(json.dumps(body, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    state["runs"] = [r for r in state["runs"] if r["id"] != run] + [
        {"id": run, "phase": state["phase"], "result": store.rel(path)}
    ]


CHOICES = {"none": (False, False), "property": (True, False), "e2e": (False, True), "both": (True, True)}


def chosen(state: dict) -> tuple[bool, bool]:
    """(property tests, end-to-end tests) that the user selected at the gate of the tasks."""
    opt = state.get("optional") or {}
    return bool(opt.get("property")), bool(opt.get("e2e"))


def optional_work(spec: spec_lint.Spec) -> tuple[list[str], list[str]]:
    """(tasks with optional property steps, e2e tasks)."""
    kinds = {t.id: spec_lint.task_kind(t) for t in spec.tasks}
    return [t.id for t in spec.tasks if kinds[t.id] != "e2e" and t.optional_steps], [
        t for t, k in kinds.items() if k == "e2e"
    ]


def optional_names(spec: spec_lint.Spec) -> list[str]:
    """The choices of the user at the gate of the tasks. Empty: the plan has no optional step."""
    props, e2e = optional_work(spec)
    if not props and not e2e:
        return []
    return ["property"] * bool(props) + ["e2e"] * bool(e2e) + ["both"] * bool(props and e2e) + ["none"]


def agent_for(kind: str) -> str:
    """spec-e2e drives the running app. spec-implementer writes all code and all tests."""
    return "spec-e2e" if kind == "verify-app" else "spec-implementer"


def find_verify_skills(store: Store) -> list[str]:
    """Each verify-<app> skill of the repository, also one that a person wrote."""
    return [store.rel(p) for folder in SKILL_FOLDERS for p in sorted((store.root / folder).glob("verify-*/SKILL.md"))]


def find_adrs(store: Store) -> list[str]:
    """Each architecture decision record as "<path> [<status>] <title>", from adr.py of spec-adr."""
    script = ADR_SKILL.parent / "scripts" / "adr.py"
    if not script.is_file():
        return []
    out, folder = [], ""
    r = subprocess.run(
        [sys.executable, "-B", str(script), "find"], cwd=store.root, capture_output=True, text=True, check=False
    )
    for line in r.stdout.splitlines():
        if m := re.match(r"FOLDER (.+) ADRS \d+ NEXT ", line):
            folder = m.group(1)
        elif line.startswith("  "):
            out.append(f"{folder}/{line.strip()}")
    return out


def test_commands(state: dict) -> list[str]:
    """One command for each suite."""
    return list(state.get("test_commands") or [])


def start_services(store: Store, state: dict) -> None:
    """Run the start command (for example a database in Docker) before verify commands run."""
    command = state.get("start_command")
    if not command:
        return
    code, log = run_command(store, command, "start")
    if code:
        raise Stop(
            f"START failed: `{command}` exit={code}. LOG {store.rel(log)}\n{tail(log)}\n"
            "Start the service, then run the same command again. This attempt does not count.",
            5,
        )


def open_gate(store: Store, state: dict, **result) -> None:
    """A gate ends the run, so the lease goes. Keep the hash of the version that the user sees."""
    record(store, state, "awaiting_approval", **result)
    state["status"], state["lease"] = "awaiting_approval", None
    state["shown"] = {k: store.digest(k) for k in outputs(state, state["phase"])}


def phase_file(state: dict) -> Path:
    phase, now_ = state["phase"], step(state)
    if now_ == "understand":
        name = UNDERSTAND[state["workflow"]]
    elif now_ in ("approach", "project", "companions"):
        name = now_
    elif now_ == "restructure":
        name = "design-approach"
    else:
        name = phase if phase in ("diagnose", "execute", "review", "sync") else "write"
    return PHASE_DIR / f"{name}.md"


def link(store: Store, *paths: Path) -> str:
    """Markdown links that the main agent copies. The user opens the file with a click."""
    return " ".join(f"[{p.name}]({store.rel(p)})" for p in paths)


def change_diff(store: Store, kinds: list[str]) -> str:
    """The differences of the documents since their approval. It also goes to a file, for the brief and the user."""
    out = []
    for k in kinds:
        old = store.work / "approved" / f"{k}.md"
        if old.is_file() and store.artifact(k).is_file():
            before, after = (p.read_text(encoding="utf-8").splitlines(True) for p in (old, store.artifact(k)))
            out += difflib.unified_diff(before, after, f"approved/{k}.md", f"{k}.md", n=1)
    diff = "".join(out)
    (store.work / "reports" / "change.diff").write_text(diff, encoding="utf-8")
    return diff


def save_approved(store: Store, kinds: list[str]) -> None:
    folder = store.work / "approved"
    folder.mkdir(exist_ok=True)
    for k in kinds:
        shutil.copy(store.artifact(k), folder / f"{k}.md")


def go_on(name: str) -> str:
    return f"CONTINUE /sdd:spec continue {name}"


# --- commands: start, next, status


def words(value: str) -> str:
    """Read the text from standard input if the value is "-". The shell then does not change it."""
    return (sys.stdin.read() if value == "-" else value).strip()


def cmd_new(store: Store, a) -> None:
    if store.path.exists():
        raise Stop(f"the spec {store.name} exists. Use: /sdd:spec continue {store.name}", 2)
    if a.new_project and a.workflow == "bugfix":
        raise Stop("a repository with no source code has no bug.", 2)
    request = words(a.request)
    if not request:
        raise Stop("--request must hold the exact request of the user.", 2)
    system = (store.root / a.system).resolve() if a.system else None
    if system and not (system.is_file() and system.is_relative_to(store.root)):
        raise Stop(f"--system must name a file of this repository. There is no {a.system}", 2)
    for d in ("reports", "extracts", "logs", "exploration", "briefs"):
        (store.work / d).mkdir(parents=True, exist_ok=True)
    (store.dir.parent / ".gitignore").write_text(f"*/{WORK}/\n", encoding="utf-8")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=store.root, capture_output=True, text=True, check=False)
    state = {
        "schema": SCHEMA,
        "name": store.name,
        "workflow": a.workflow,
        "base_commit": head.stdout.strip() if head.returncode == 0 else None,
        "test_commands": [],
        "start_command": None,
        "time_limit": TIME_LIMIT,
        "tools": None,  # the lint, format and type commands that somebody found
        "missing": [],  # the kinds with no tool, for example "Go lint"
        "checks": {"want": [], "add": []},  # what the final task runs, and the tools that this spec adds
        "offers": {},  # what the user wants of the companion skills and the missing tools
        "wait": [],
        "baseline": None,
        "phase": FLOWS[a.workflow][0],
        "status": "running",
        "lease": None,
        "artifacts": {},
        "tasks": {},
        "deviations": [],
        "reviews": 0,
        "runs": [],
        "created": stamp(now()),
        "understanding": None,  # what the user confirmed before the first document
        "approach": None,  # the approach and the stack that the user selected
        "parked": [],  # technical wishes from the interview about the requirements
    }
    if system:
        state["system"] = store.rel(system)  # the system design that this spec builds a part of
    if a.new_project:
        state["project"] = None  # the design approach and the verify skill that the user selects
        state["no_suite"], state["tools"] = True, {}
    (store.work / "request.md").write_text(request + "\n", encoding="utf-8")
    store.path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print(f"CREATED {store.rel(store.dir)} workflow={a.workflow}")
    if a.new_project:
        print("NEW PROJECT The repository has no source code. Start no explorer for its code.")
    if a.workflow != "bugfix":
        print("".join(f"{l}\n" for l in recommend(store, ASKED_FIRST)), end="")
    cmd_next(store, argparse.Namespace(run=None, take=False))


def cmd_next(store: Store, a) -> None:
    """Claim the next phase and print what to read. This is the entry point of each run."""
    with store.edit() as state:
        if state["status"] == "done":
            print(f"DONE {store.name}. All phases are complete.")
            return
        need_no_drift(store, state)
        if state["status"] == "awaiting_approval":
            print(
                f"SPEC {store.name} PHASE {state['phase']}. The gate is open.\n"
                f"Run: spec.py gate {store.name}. Show the result to the user. Then use approve or reject."
            )
            return
        lease = state.get("lease")
        if lease and lease["run"] != a.run and not a.take and lease["expires"] > stamp(now()):
            raise Stop(
                f"run {lease['run']} holds this spec until {lease['expires']}. "
                "If no other session works on it, run next again with --take.",
                3,
            )
        if not lease or a.take or lease["run"] != a.run:
            numbers = [int(r["id"][1:]) for r in state["runs"]] + [int(lease["run"][1:]) if lease else 0]
            state["lease"] = {"run": f"r{max(numbers) + 1}", "expires": ""}
        phase = state["phase"]
        print(
            f"RUN {state['lease']['run']} SPEC {store.name} WORKFLOW {state['workflow']} PHASE {phase} STATUS {state['status']}"
        )
        if state["status"] == "blocked":
            for t, v in state["tasks"].items():
                if v["status"] == "blocked":
                    print(f"BLOCKED task {t} after {v['attempts']} attempts. LOG {v.get('log')}")
            print(f"Ask the user. Then run: spec.py unblock {store.name} TASK")
        if step(state) == "companions":  # a skill can also come from a person
            state["wait"] = [n for n in state["wait"] if not made(store, n)]
        print(f"READ {phase_file(state)}")
        if step(state) == "companions":
            print_wait(store, state)
            state["lease"] = None  # this session stops here, and a later one continues
            return
        if step(state) != "work":
            print_interview(store, state)
            return
        if phase == "review":
            print_review_briefs(store, state)
        elif phase != "execute":
            read_facts(store, state)
            print(f"BRIEF {store.rel(write_brief(store, state))}")
        if phase == "diagnose":
            start_diagnosis(store)


def route(word: str) -> list[str]:
    """The line with the path of another skill, or nothing if it is not installed. The phase then uses research."""
    return [f"{word} {ROUTES[word]}"] if ROUTES[word].is_file() else []


def system_design(state: dict) -> list[str]:
    """The line with the document that the user approved for several specs."""
    return [f"SYSTEM {state['system']}"] if state.get("system") else []


def shared(state: dict) -> list[str]:
    """The decisions that exist before this spec: the system design and the decision records."""
    return system_design(state) + ([f"ADRS {' '.join(state['adrs'])}"] if state.get("adrs") else [])


def print_interview(store: Store, state: dict) -> None:
    """The input of an interview. The brief of the document comes after the answer of the user."""
    before = [store.artifact(k) for k in inputs(state, state["phase"])]
    print(f"IN {' '.join(store.rel(f) for f in known(store, *before))}")
    print("".join(f"{l}\n" for l in system_design(state)), end="")
    for asked in state.get("asked", []):
        print(f"ASKED {asked}")
    if "project" not in state and (names := open_offers(store, state)):
        print(f"OFFERS {', '.join(names)}. After the explorers, READ {PHASE_DIR / 'companions.md'}")
    if step(state) == "understand":
        print(f"The brief of this phase comes after: spec.py agree {store.name} …")
        return
    if state.get("project", True) is None and step(state) == "approach":
        print(f"NEW PROJECT The repository has no source code. READ {PHASE_DIR / 'project.md'}")
    if "restructure" in state:
        print(f"RESTRUCTURE {state['restructure']['request']}")
    print("".join(f"{l}\n" for l in route("STACK")), end="")
    if step(state) == "project":
        print(f"ASK approach {' '.join(open_offers(store, state))}".strip())
        print("".join(f"{l}\n" for l in route("APPROACHES")), end="")
        print(f"VERIFY_GUIDE {VERIFY_GUIDE}")
        print(f"The brief of this phase comes after: spec.py project {store.name} …")
        return
    if step(state) == "restructure":
        print("".join(f"{l}\n" for l in route("APPROACHES")), end="")
        print(f"The brief of this phase comes after: spec.py project {store.name} …")
        return
    for wish in state["parked"]:
        print(f"PARKED {wish}")
    print(f"The brief of this phase comes after: spec.py approach {store.name} …")


def answers(store: Store) -> dict[str, dict]:
    """The answers that hold for the repository: {"verify": {"answer": "no", "quote": …}}."""
    path = store.root / OFFERS
    try:
        found = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        return {k.lower(): v for k, v in found.items() if v["answer"]}
    except (*BAD_REPORT, AttributeError):
        return {}


def keep_answer(store: Store, name: str, answer: str, quote: str = "") -> None:
    found = answers(store) | {name.lower(): {"answer": answer, "quote": quote, "at": stamp(now())}}
    (store.root / OFFERS).write_text(json.dumps(found, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def made(store: Store, name: str) -> bool:
    """The repository has the result of the companion skill."""
    return bool(standards_skills(store) if name == "standards" else find_verify_skills(store))


def open_offers(store: Store, state: dict) -> list[str]:
    """What the user did not answer yet: the companion skills with no result here, and the kinds with no tool. A bugfix
    gets no offer."""
    if state["workflow"] == "bugfix" or "offers" not in state:
        return []
    no = {k for k, v in answers(store).items() if v["answer"] == "no"}
    names = [n for n in ASKED_FIRST if COMPANIONS[n].is_file() and not made(store, n)] + state["missing"]
    return [n for n in names if n.lower() not in no and n not in state["offers"]]


def scans_open(store: Store, state: dict) -> bool:
    return state["workflow"] != "bugfix" and "offers" in state and SCANS not in answers(store)


def need_offers(store: Store, state: dict) -> None:
    """The user answers each offer before the design. A new project has its own round for them."""
    read_facts(store, state)
    if "project" not in state and (names := open_offers(store, state)):
        raise Stop(f"no answer for: {', '.join(names)}. READ {PHASE_DIR / 'companions.md'}", 2)


def recommend(store: Store, names: Collection[str]) -> list[str]:
    """A companion skill that is not installed gets one recommendation in a repository."""
    new = [n for n in names if not COMPANIONS[n].is_file() and n not in answers(store)]
    new = [n for n in new if n not in ASKED_FIRST or not made(store, n)]
    for n in new:
        keep_answer(store, n, "recommended")
    return [f"RECOMMEND {GIVES[n]}. It is not installed. Tell the user this one time, and continue" for n in new]


def add_tools(state: dict, pairs: list[str]) -> None:
    """The tools that this spec adds: "lint=Ruff", or "Go lint=golangci-lint" for one language."""
    for pair in pairs:
        gap, _, tool = (x.strip() for x in pair.partition("="))
        if not tool or gap.split()[-1:] and gap.split()[-1] not in spec_lint.CHECK_KINDS or not gap:
            raise Stop(
                f"--add {pair}: use 'lint=<tool>' or '<language> lint=<tool>'. The kinds: lint, format, types.", 2
            )
        state["checks"]["add"].append(f"{gap}={tool}")
        state["offers"][gap] = tool
    plan_checks(state)


def plan_checks(state: dict) -> None:
    """The final task runs each kind that has a command now, or that this spec adds."""
    kinds = {*(state["tools"] or {}), *(x.split("=")[0].split()[-1] for x in state["checks"]["add"])}
    state["checks"]["want"] = [k for k in spec_lint.CHECK_KINDS if k in kinds]


def last_answer(text: str) -> str:
    """The exact words of the user after the last "A:" line."""
    if not (re.search(r"^Q:", text, re.MULTILINE) and re.search(r"^A:[ \t]*\S", text, re.MULTILINE)):
        raise Stop('the text must have the lines "Q: <what you showed>" and "A: <exact words of the user>".', 2)
    return re.split(r"^A:\s*", text, flags=re.MULTILINE)[-1].strip()


def cmd_offer(store: Store, a) -> None:
    """Print what the user did not answer yet, or record the answers. A "no" holds for each later spec."""
    text = words(a.text or "")
    with store.edit() as state:
        read_facts(store, state)
        open_ = open_offers(store, state)
        if not (a.yes or a.no or a.add):
            scans = [SCANS] * scans_open(store, state)
            lines = [f"OFFER {n}{': ' + GIVES[n] if n in GIVES else ' has no tool'}" for n in [*open_, *scans]]
            lines += route("STACK") if {*open_} & {*state["missing"]} else []
            lines += route("DEVSECOPS") if scans else []
            print("\n".join(lines or ["NO OFFER"]))
            return
        quote = last_answer(text)
        named = [*a.yes, *a.no, *(x.partition("=")[0].strip() for x in a.add)]
        problems = [f"{n} is not an offer" for n in [*a.yes, *a.no] if n not in {*open_, *GIVES}]
        problems += [f"{n} has two answers" for n in dict.fromkeys(named) if named.count(n) > 1]
        problems += [f"--yes {n} names no tool. Use --add '{n}=<tool>'" for n in a.yes if n not in GIVES]
        if problems:
            raise Stop("; ".join(problems) + ".", 2)
        before, lease = step(state), state["lease"]
        for n in a.no:
            keep_answer(store, n, "no", quote)
        for n in {"design-approach", SCANS} & {*a.yes}:  # a script cannot see if the repository has the result
            keep_answer(store, n, "yes", quote)
        state["offers"] |= dict.fromkeys((n for n in a.yes if n in ASKED_FIRST), "yes")
        wait = [*state["wait"], *(n for n in a.yes if n in ASKED_FIRST)]
        state["wait"] = [n for n in dict.fromkeys(wait) if n not in a.no]
        add_tools(state, a.add)
    add_note(store, "Offers", text)
    go_next(store, before, lease)


def print_wait(store: Store, state: dict) -> None:
    """Each skill that another session writes, because its work would fill this one."""
    scope = f"new spec {store.name}" if "project" in state else "new"
    for n in state["wait"]:
        do, command = (scope, "spec-steering") if n == "standards" else ("verify", "spec-setup")
        print(
            f"WAIT {n}: no such skill exists yet\nPROMPT Read {COMPANIONS[n]} and do: {do}\nCOMMAND /sdd:{command} {do}"
        )
    print(f"If the user does not want to wait: spec.py offer {store.name} --no <name> …\n{go_on(store.name)}")


def go_next(store: Store, before: str, lease: dict | None) -> None:
    """The same run continues, if next stopped for this answer."""
    state = store.load()
    if (lease or before == "companions") and state["status"] == "running" and step(state) != before:
        cmd_next(store, argparse.Namespace(run=lease and lease["run"], take=False))


def cmd_agree(store: Store, a) -> None:
    """Record what the user and the agent agree on, before the first document. The last one wins."""
    text, quote = words(a.text), words(a.quote or "")
    with store.edit() as state:
        bug = state["workflow"] == "bugfix"
        absent = [
            f
            for f in (BUG_FIELDS if bug else FIELDS)
            if not re.search(rf"^\s*(?:[-*]\s+)?\*\*{f}:?\*\*:?[ \t]*\S", text, re.IGNORECASE | re.MULTILINE)
        ]
        if absent:
            raise Stop(
                f"the text does not state: {', '.join(absent)}. Use one list item for each: - **{absent[0]}:** text", 2
            )
        if not quote and not bug:  # the symptoms of a bug come from the user, and the diagnosis proves them
            raise Stop("--quote must hold the exact words of the user.", 2)
        need_offers(store, state)
        before, lease = step(state), state["lease"]
        state["understanding"] = {"at": stamp(now()), "quote": quote}
    add_note(store, "Understanding", text + (f"\n\nThe user: {quote}" if quote else ""))
    go_next(store, before, lease)


def cmd_park(store: Store, a) -> None:
    """Keep a technical wish of the user for the design. The requirements do not hold it."""
    wish = " ".join(words(a.text).split())
    if not wish:
        raise Stop("give the words of the user.", 2)
    with store.edit() as state:
        state["parked"] = list(dict.fromkeys([*state.get("parked", []), wish]))
    add_note(store, "Parked for the design", wish)


def cmd_asked(store: Store, a) -> None:
    """The request asks for options. The question about the approach then answers it."""
    asked = [w for w in map(words, a.words) if w]
    if not asked:
        raise Stop("give the exact words of the user.", 2)
    with store.edit() as state:
        if step(state) != "understand":
            raise Stop(f"this is only for the request. Answer a later question now. READ {PHASE_DIR / 'options.md'}", 2)
        state["asked"] = list(dict.fromkeys([*state.get("asked", []), *asked]))
    print("ASKED. The options come with the question about the approach, before the design.")


def cmd_restructure(store: Store, a) -> None:
    """The user wants another design approach or other folders in a repository with code. The design waits for the choice."""
    request = " ".join(words(a.text).split())
    if not request:
        raise Stop("give the exact words of the user.", 2)
    with store.edit() as state:
        flow = FLOWS[state["workflow"]]
        if "project" in state:
            raise Stop("a new project gets the question about the design approach without this command.", 2)
        if state["workflow"] == "bugfix":
            raise Stop("a bugfix moves no code. Start another spec for the new design approach.", 2)
        if state["phase"] not in flow[: 1 + max(flow.index(p) for p in APPROACH_PHASES if p in flow)]:
            raise Stop("the design is approved. Start another spec for the new design approach.", 2)
        if state["status"] == "awaiting_approval":
            raise Stop(f"a gate is open. First run: spec.py reject {store.name} --note …", 2)
        state["restructure"] = {"request": request}
    add_note(store, "Another design approach", request)
    print("RESTRUCTURE. The question about the design approach comes after the approach, before the design.")


SUBAGENT = "REPORT Your last message is the four report lines of your instructions, and no other text."


def write_lines(store: Store, name: str, lines: list[str]) -> str:
    """Write the brief of one subagent. Each one has its own file, because they run at the same time."""
    path = store.work / "briefs" / f"{name}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join([*lines, SUBAGENT]) + "\n", encoding="utf-8")
    return f"BRIEF {store.rel(path)}"


def find_commands(store: Store, state: dict) -> list[str]:
    """The lines that tell the finder which commands nobody found yet. NO: the user refused a tool for it."""
    out = [] if test_commands(state) or state.get("no_suite") else ["FIND the test commands"]
    if state.get("tools", {}) is None:
        out.append("FIND the lint, format and type commands")
        out += [f"NO {k}" for k, v in answers(store).items() if v["answer"] == "no" and k not in GIVES]
    return out


def cmd_explore(store: Store, a) -> None:
    """Write one brief for each focus. One spec-explorer reads each brief."""
    asked = [(k.strip().lower(), t.strip()) for k, _, t in (f.partition(":") for f in a.focus)]
    kinds = [k for k, _ in asked]
    unknown = [k for k in kinds if k not in FOCUS]
    if unknown:
        raise Stop(f"no focus {', '.join(unknown)}. Use: {', '.join(FOCUS)}", 2)
    if len(kinds) > EXPLORERS or len(set(kinds)) < len(kinds):
        raise Stop(f"use 1 to {EXPLORERS} different focuses in one command.", 2)
    if ("domain", "") in asked:
        raise Stop('the focus domain needs its question: "domain: <question>"', 2)
    with store.edit() as state:
        early = [k for k in kinds if FOCUS[k]] if step(state) == "understand" else []
        if early and state["workflow"] in ("requirements-first", "quick"):
            raise Stop(
                f"{', '.join(early)}: a technical focus comes after the requirements. Now use: behavior, history, domain",
                2,
            )
        read_facts(store, state)
        before = [store.artifact(k) for k in order(state)]
        finder = next((k for k in ("behavior", "architecture") if k in kinds), None)
        for kind, text in asked:
            out = store.work / "exploration" / f"{kind}.md"
            lines = [
                f"SPEC {store.name} WORKFLOW {state['workflow']} PHASE {state['phase']}",
                f"FOCUS {kind}" + (f": {text}" if text else ""),
                f"IN {' '.join(store.rel(f) for f in known(store, *before) if f != out)}",
                f"OUT {store.rel(out)}",
                *system_design(state),
                *(find_commands(store, state) if kind == finder else []),
                *([f"ADR {x}" for x in find_adrs(store)] if kind in ("history", "architecture") else []),
                *(route("STACK") if kind == "stack" else []),
                *(route("APPROACHES") if kind == "architecture" else []),
            ]
            print(write_lines(store, f"explore-{kind}", lines))


def cmd_analyze(store: Store, a) -> None:
    """Write the brief of spec-analyst. The phase selects its job, if the user did not."""
    with store.edit() as state:
        if state["phase"] == "diagnose":
            raise Stop("the bug has no diagnosis yet. Finish the phase diagnose first.", 2)
        job = a.job or ("approaches" if state["phase"] == "design" or step(state) == "approach" else "requirements")
        out = store.work / "reports" / ("approaches.json" if job == "approaches" else "analysis.json")
        out.unlink(missing_ok=True)  # an old report must not look like the new one
        lines = [
            f"SPEC {store.name} WORKFLOW {state['workflow']} PHASE {state['phase']}",
            f"JOB {job}",
            f"IN {' '.join(store.rel(f) for f in known(store, *(store.artifact(k) for k in order(state))))}",
            f"OUT {store.rel(out)}",
        ]
        if job == "approaches":
            lines += [*route("STACK"), f"PRINCIPLES {SKILL.parent}", *(f"PARKED {w}" for w in state.get("parked", []))]
        lines += shared(state) if job == "approaches" else system_design(state)
    print(write_lines(store, "analyst", lines))


def cmd_research(store: Store, a) -> None:
    """Write the brief of spec-explorer for the needs that no table of the stack answers."""
    needs = [n for n in map(words, a.need) if n]
    if not needs:
        raise Stop("give the need.", 2)
    with store.edit() as state:
        read_facts(store, state)
        early = step(state) == "understand" and state["workflow"] in ("requirements-first", "quick")
        if early and not set(needs) <= {*state["missing"], SCANS}:
            raise Stop("a library or an approach comes after the requirements. Park the wish: spec.py park", 2)
        state["research"] = list(dict.fromkeys([*state.get("research", []), *needs]))
        needs = [n for n in state["research"] if n in needs or option_gaps(store, [n])]
        options = store.artifact("options")
        before = [store.artifact(k) for k in order(state)]
        lines = [
            f"SPEC {store.name} WORKFLOW {state['workflow']} PHASE {state['phase']}",
            "FOCUS options",
            *(f"NEED {n}" for n in needs),
            *route("STACK"),
            f"IN {' '.join(store.rel(f) for f in known(store, *before) if f != options)}",
            f"OUT {store.rel(options)}",
            *([f"STANDARDS {' '.join(state['standards'])}"] if state.get("standards") else []),
            *shared(state),
        ]
    print(write_lines(store, "options", lines))


def option_gaps(store: Store, needs: list[str]) -> list[str]:
    """The needs with no part in options.md. The agent and the user judge what a part says."""
    file = store.artifact("options")
    text = file.read_text(encoding="utf-8") if file.is_file() else ""
    parts = {m[1].strip() for m in re.finditer(r"(?m)^## (.+)$", text)}
    return [f'no part "## {need}"' for need in needs if need not in parts]


def cmd_approach(store: Store, a) -> None:
    """Record the approach and the stack that the user selected, or why the change has only one real approach."""
    text, reason = words(a.text or ""), words(a.none or "")
    if bool(text) == bool(reason):
        raise Stop('give the question and the exact answer, or --none "<reason>".', 2)
    if text and not (re.search(r"^Q:", text, re.MULTILINE) and re.search(r"^A:[ \t]*\S", text, re.MULTILINE)):
        raise Stop(
            'the text must have the lines "Q: <the approaches that you showed>" and "A: <exact words of the user>".', 2
        )
    with store.edit() as state:
        if reason and "approach" not in state:  # an answer can come without the question: the user asked for options
            raise Stop("this spec has no question about the approach.", 2)
        if reason and "project" in state:
            raise Stop("a new project needs the approach and its full library list. Show them.", 2)
        if reason and state.get("asked"):
            raise Stop("the user asked for options: " + "; ".join(state["asked"]) + ". Show them.", 2)
        if reason and state.get("parked"):
            raise Stop(
                "the user has technical wishes: " + "; ".join(state["parked"]) + ". Show the approach that uses them.",
                2,
            )
        if text and (gaps := option_gaps(store, state.get("research", []))):
            raise Stop("options.md is not complete: " + "; ".join(gaps) + ". Start spec-explorer again.", 2)
        need_offers(store, state)  # in design-first, the first explorer runs after the agreement
        before, lease = step(state), state["lease"]
        state["approach"] = (
            {"none": reason} if reason else {"answer": re.split(r"^A:\s*", text, flags=re.MULTILINE)[-1]}
        )
        state["approach"]["at"] = stamp(now())
        add_tools(state, a.add)
    add_note(store, "Approach", text or f"Only one real approach, and no new library or server. {reason}")
    go_next(store, before, lease)


def check_lines(state: dict) -> list[str]:
    """What the design and the tasks need to know about the lint, format and type tools."""
    plan = state.get("checks") or {}
    if not plan.get("want"):
        return []
    lines = [f"CHECKS {kind} `{c}`" for kind, found in (state["tools"] or {}).items() for c in found]
    return [*lines, *(f"CHECKS_ADD {x}" for x in plan["add"]), f"CHECKS_GUIDE {CHECKS_GUIDE}"]


def structure(state: dict) -> dict:
    """The design approach that the user selected: {"approaches": {app: name}, "folders", "tree"}, and "move" in a
    repository with code. Empty: this spec has no such question."""
    return state.get("restructure") or state.get("project") or {}


def read_structure(a, text: str, new: bool) -> dict:
    """The selected design approach of each app and the selected tree."""
    if not (re.search(r"^Q:", text, re.MULTILINE) and re.search(r"^A:[ \t]*\S", text, re.MULTILINE)):
        raise Stop(
            'the text must have the lines "Q: <the design approaches that you showed>" and "A: <exact words of the user>", '
            "and the selected tree in a ```text block.",
            2,
        )
    tree = re.findall(r"(?ms)^```text\n(.*?)^```", text)
    lines = list(enumerate(tree[-1].splitlines())) if tree else []
    folders = [f for _, f in spec_lint.top_folders(lines)]
    if not folders:
        raise Stop("the text has no ```text block with the selected folders. Each folder ends with /.", 2)
    pairs = [[x.strip() for x in d.split("=", 1)] for d in a.design]
    if not pairs or any(len(x) != 2 or not all(x) for x in pairs) or len({x[0] for x in pairs}) < len(pairs):
        raise Stop("give --design '<app>=<design approach>' one time for each app, for example 'server=Layered'.", 2)
    if bool(a.move) == new:
        raise Stop(
            "--move is only for a repository with code."
            if new
            else "--move has no value: all, modules or none. Ask the user how far the move goes.",
            2,
        )
    return {
        "approaches": dict(pairs),
        "folders": list(dict.fromkeys(folders)),
        "tree": spec_lint.folder_paths(lines),
        **({"move": a.move} if a.move else {}),
    }


def cmd_project(store: Store, a) -> None:
    """Record the design approach and its folders. In a new project, also the standards and the verify skill."""
    text = words(a.text)
    with store.edit() as state:
        new = "project" in state
        if not new and "restructure" not in state:
            raise Stop(
                "this is not a new project. Its folders exist already. If the user wants other ones, first run: "
                f"spec.py restructure {store.name} …",
                2,
            )
        if state["approach"] is None:
            raise Stop(f"{OPEN_STEP['approach']}. Record it first.", 2)
        if not new and (a.standards or a.verify or a.tool):
            raise Stop("--standards, --verify and --tool are only for a new project.", 2)
        project = {**(state["project" if new else "restructure"] or {}), **read_structure(a, text, new)}
        for offer in open_offers(store, state) if new else ():
            if getattr(a, offer) is None:
                raise Stop(f"--{offer} has no value. Ask the user, and give the answer.", 2)
        if a.verify:
            if a.verify != "no" and not VERIFY_FOLDER.fullmatch(a.verify):
                raise Stop(
                    f'--verify is "no" or the folder of the skill, for example .claude/skills/verify-{store.name}.', 2
                )
            if a.verify != "no" and not words(a.tool or ""):
                raise Stop("--tool must name the tool that the user selected.", 2)
            project["verify"], project["tool"] = (None, None) if a.verify == "no" else (a.verify, words(a.tool))
        for offer in ASKED_FIRST:
            if getattr(a, offer) == "no":
                keep_answer(store, offer, "no", last_answer(text))
        if a.standards == "yes":
            state["wait"] = ["standards"]
        before, lease = step(state), state["lease"]
        state["project" if new else "restructure"] = {**project, "at": stamp(now())}
    add_note(store, "Design approach", text)
    more = f"verify={project.get('verify') or 'no'}" if new else f"move={project['move']}"
    print(f"PROJECT folders={','.join(project['folders'])} {more}")
    go_next(store, before, lease)


def planned_skill(state: dict) -> dict:
    """The verify skill that the user wants and that a task of this spec creates: {"verify": folder, "tool": name}."""
    project = state.get("project") or {}
    return project if project.get("verify") else {}


def design_forms(state: dict) -> list[str]:
    """The templates that change design.md for this spec. A design that needs none does not read them."""
    forms = {
        "design-bugfix": state["workflow"] == "bugfix",
        "design-first": state["workflow"] == "design-first",
    }
    return [name for name, wanted in forms.items() if wanted]


def write_brief(store: Store, state: dict) -> Path:
    """The input of the phase, as a file. The main agent writes the documents and the diagnosis."""
    phase = state["phase"]
    kinds = outputs(state, phase)
    designs = phase in APPROACH_PHASES or phase == "sync" and "design" in kinds
    plans = designs or "tasks" in kinds
    lines = [f"SPEC {store.name} WORKFLOW {state['workflow']} PHASE {phase}", f"TOOL {TOOL}"]
    if phase == "diagnose":
        files, out = [store.work / "request.md"], [store.artifact("diagnosis")]
        lines.append(f"TEMPLATE {SKILL / 'templates' / 'diagnosis.md'}")
        lines.append(f"CHECK {TOOL} diagnosed {store.name}")
        lines += [f"VERIFY {s}" for s in find_verify_skills(store)]
        lines += [*find_commands(store, state), *(f"ADR {x}" for x in find_adrs(store))]
    else:
        options = store.artifact("options")
        files = [f for f in notes(store) if f != options] + [store.artifact(i) for i in inputs(state, phase)]
        out = [store.artifact(k) for k in kinds]
        names = [*(kinds if phase in ("plan", "sync") else [phase]), *(design_forms(state) if designs else [])]
        lines.append(f"TEMPLATE {' '.join(str(SKILL / 'templates' / f'{n}.md') for n in names)}")
        lines.append(f"RULES {SKILL / 'templates' / 'rules.md'}")
        if designs:  # the folder only: with a list of files, the writer opens each one
            lines.append(f"PRINCIPLES {SKILL.parent}")
            if options.is_file():
                lines.append(f"OPTIONS {store.rel(options)}")
        lines.append(f"LINT python3 {SKILL / 'scripts' / 'spec_lint.py'} {store.rel(store.dir)}")
    lines.append(f"IN {' '.join(store.rel(f) for f in files if f.is_file())}")
    lines.append(f"OUT {' '.join(store.rel(f) for f in out)}")
    if designs:
        plan = planned_skill(state)
        state["verify_skills"] = find_verify_skills(store) or ([f"{plan['verify']}/SKILL.md"] if plan else [])
    if state.get("verify_skills") and plans:
        lines.append(f"VERIFY {' '.join(state['verify_skills'])}")
        if (plan := planned_skill(state)) and not (store.root / plan["verify"] / "SKILL.md").is_file():
            lines.append(
                f"VERIFY_SKILL {plan['verify']} does not exist yet. A verify-skill task creates it with {plan['tool']}"
            )
    if (chosen_ := structure(state)) and designs:
        lines += [
            f"DESIGN_APPROACH {spec_lint.app_title(app)}={name}" for app, name in chosen_.get("approaches", {}).items()
        ]
        lines.append(f"FOLDERS {' '.join(f + '/' for f in chosen_['folders'])} The tree is in ANSWERS")
        if chosen_.get("move", "none") != "none":
            lines.append(f"MOVE {chosen_['move']}")
    if plans:
        lines += check_lines(state)
    lines += [f"TEST {c}" for c in test_commands(state)]
    if state.get("start_command"):
        lines.append(f"START {state['start_command']} (spec.py runs it before each verify command)")
    if state.get("standards") and plans:
        lines.append(f"STANDARDS {' '.join(state['standards'])}")
    if (store.dir / PROPOSALS).is_file() and plans:
        lines.append(f"PROPOSALS {store.rel(store.dir / PROPOSALS)}")
    if phase not in ("diagnose", "tasks"):  # the design already obeys them
        lines += shared(state)
    feedback = sorted((store.work / "reports").glob(f"feedback-{phase}-*.md"), key=lambda p: p.stat().st_mtime)
    if feedback:
        lines.append(f"FEEDBACK {store.rel(feedback[-1])}")
    if store.artifact("interview").is_file():
        lines.append(f"ANSWERS {store.rel(store.artifact('interview'))}")
    if phase == "sync":
        change_diff(store, kinds)
        lines.append(f"CHANGE {store.rel(store.work / 'reports' / 'change.diff')}")
    path = store.work / "brief.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def cmd_status(store: Store | None, a) -> None:
    paths = [store.path] if store else sorted((repo_root() / ".specs").glob(f"*/{WORK}/state.json"))
    if not paths:
        print("There is no open spec in .specs/.")
    for path in paths:
        s = json.loads(path.read_text(encoding="utf-8"))
        done = sum(t["status"] == "done" for t in s["tasks"].values())
        tasks = f" tasks={done}/{len(s['tasks'])}" if s["tasks"] else ""
        print(f"{s['name']} workflow={s['workflow']} phase={s['phase']} status={s['status']}{tasks}")


def cmd_set(store: Store, a) -> None:
    with store.edit() as state:
        if a.key == "test_command":  # one more suite
            commands = test_commands(state)
            state["no_suite"] = a.value == "none" and not commands
            state["test_commands"] = commands + [a.value] * (a.value not in (*commands, "none"))
        elif a.key == "time_limit":
            if not re.fullmatch(r"[1-9]\d*", a.value):
                raise Stop("time_limit is a number of minutes, for example 40.", 2)
            state["time_limit"] = int(a.value)
        elif a.key == "base_commit":  # the fixed point of the review
            r = subprocess.run(
                ["git", "rev-parse", "--verify", f"{a.value}^{{commit}}"],
                cwd=store.root,
                capture_output=True,
                text=True,
                check=False,
            )
            if r.returncode:
                raise Stop(f"{a.value} is not a commit.", 2)
            state["base_commit"] = a.value = r.stdout.strip()
        else:
            state[a.key] = a.value
        print(f"SET {a.key}={a.value}")
        if a.key == "base_commit" and state["phase"] == "review" and review_round(state)["stage"] == "briefed":
            print_review_briefs(store, state)  # the briefs of this round get the new fixed point, so no next is needed


def add_note(store: Store, title: str, text: str) -> None:
    with open(store.artifact("interview"), "a", encoding="utf-8") as f:
        f.write(f"## {title} {stamp(now())}\n\n{text}\n\n")
    print(f"LOGGED {store.rel(store.artifact('interview'))}")


def cmd_log(store: Store, a) -> None:
    """Append the questions of one round and their exact answers to interview.md."""
    add_note(store, "Answers", words(a.text))


# --- commands: gates


def summary(store: Store, kinds: list[str]) -> list[str]:
    """The facts that the user approves at this gate, so that the main agent does not read the artifact."""
    spec, out = store.spec(), []
    for kind in kinds:
        doc = spec.docs.get(kind)
        if not doc:
            continue
        if kind in ("requirements", "bugfix"):
            out += [f"  Success criteria {item}" for item in spec_lint.success_criteria(doc)]
            titles = [
                s.title
                for s in doc.sections
                if s.level == 3 and (s.title.startswith("Requirement ") or kind == "bugfix")
            ]
            for t in titles:
                n = re.match(r"Requirement (\d+)", t)
                group = t.split()[0].lower()
                count = sum(c.id.startswith(f"{n.group(1)}.") if n else c.group == group for c in spec.criteria)
                if count:
                    out.append(f"  {t} ({count} criteria)")
        elif kind == "design":
            table = doc.find(r"flows")
            out += [f"  Design approach {line}" for line in spec_lint.approach_lines(doc)]
            out += [
                f"  Flow {row['flow']}: {row['trigger']} → {row['data out']}"
                for _, row in (spec_lint.parse_table(doc, table, *spec_lint.FLOW_COLUMNS) if table else None) or []
            ]
            alt = doc.find(r"alternatives considered")
            out += [f"  {s.title}" for s in (doc.children(alt) if alt else []) if s.title.lower().startswith("shape")]
            key = doc.find(r"key (design )?decisions")
            out += [
                f"  {row['decision']}: {row.get('rationale', '')}"
                for _, row in (spec_lint.parse_table(doc, key, "decision") if key else None) or []
                if row["decision"].lower().startswith("not now")
            ]
            for label in ("Reason", "Safety fact", "Proof"):
                found = re.findall(rf"\*\*{label}:?\*\*:?\s*(.+)", "\n".join(doc.lines), re.IGNORECASE)
                out += [f"  {label}: {text}" for text in found]  # each flow can have its own safety fact
            for seam, n in spec.seams.items():
                line = doc.lines[n - 1].strip().lstrip("-*| ").replace("**", "")
                out.append(f"  Seam {seam} ({spec.seam_sizes[seam]})" if table else f"  Seam {line}")
            if table and not doc.find(r"data models"):
                out.append("  No data changes")
            out.append(f"  {len(spec.cases)} test cases, {len(spec.properties)} properties")
            by_test, by_app = spec_lint.proofs(spec)
            if only := [c.id for c in spec.criteria if c.id in by_app - by_test]:
                out.append(f"  Only an app flow proves: {', '.join(only)}")
            if folders := spec_lint.new_folders(spec):
                out.append(f"  New folders outside the selected tree: {', '.join(folders)}")
            out += [
                f"  App {c} ({skill}): {flow} → {expected}"
                for c, (_, (skill, flow, expected, _)) in spec.checks.items()
            ]
        elif kind == "tasks":
            titles = {t.id: t.title for t in spec.tasks}
            for wid, ids in spec_lint.parse_graph(doc)[2] or []:
                out.append(f"  Wave {wid}: " + "; ".join(f"{i}. {titles.get(i, '?')}" for i in ids))
            steps = [f"{sid} {title}" for t in spec.tasks for sid, title, _ in t.subtasks if sid in t.optional_steps]
            if steps:
                out.append(f"  Optional steps: {'; '.join(steps)}")
    return out


def design_is_final(state: dict) -> bool:
    """The user approved the design, and no later phase writes it again. In design-first, the requirements phase does."""
    art, flow = state["artifacts"].get("design", {}), FLOWS[state["workflow"]]
    phase = state["sync"]["resume"] if state["phase"] == "sync" else state["phase"]
    return (
        bool(art.get("approved"))
        and not art.get("stale")
        and all("design" not in outputs(state, p) for p in flow[flow.index(phase) :])
    )


def design_decisions(store: Store) -> list[str]:
    """The design approach, the selected shape and each row of Key Decisions. These are the candidates for an ADR."""
    doc = store.spec().docs["design"]
    area = doc.find(r"design approach", (3,))
    new = area and spec_lint.code_lines(doc, area)  # with no diagram, the section only names what the code has
    out = [f"DECISION Design approach {line}" for line in spec_lint.approach_lines(doc)] if new else []
    alt, key = doc.find(r"alternatives considered"), doc.find(r"key (design )?decisions")
    if alt:
        reason = re.search(r"\*\*Reason:?\*\*:?\s*(.+)", doc.body(alt), re.IGNORECASE)
        out += [
            f"DECISION {re.sub(r' *[(]selected[)]', '', s.title, flags=re.IGNORECASE)}"
            + (f". Reason: {reason.group(1)}" if reason else "")
            for s in doc.children(alt)
            if "(selected)" in s.title.lower()
        ]
    if key:
        lines = [line.strip() for _, line in doc.prose(key.line + 1, key.end)]
        rows = [[c.strip() for c in re.split(r"(?<!\\)\|", line.strip("|"))] for line in lines if line.startswith("|")][
            2:
        ]
        out += [
            f"DECISION {row[0]}: {'. '.join(c for c in row[1:] if c)}"
            for row in rows
            if not row[0].lower().startswith("not now")
        ]
        out += [f"DECISION {line[2:]}" for line in lines if re.match(r"[-*] ", line)]
    return out


def cmd_decisions(store: Store, a) -> None:
    """Print the decisions of an approved design. Only spec-adr needs it."""
    if store.path.is_file():
        state = store.load()
        if not design_is_final(state):
            raise Stop(
                f"the design of {store.name} has no final approval (phase {state['phase']}, status {state['status']}). Finish its gate first.",
                2,
            )
        need_no_drift(store, state)
        status = "approved"
    elif all(store.artifact(k).is_file() for k in ("design", "tasks")):  # a done spec has no .flow/
        status = "finished"
    else:
        raise Stop(f"there is no approved design of {store.name} in {store.root / '.specs'}.", 2)
    print("\n".join([f"DESIGN {store.rel(store.artifact('design'))} {status}", *design_decisions(store)]))


def cmd_gate(store: Store, a) -> None:
    """Check the artifact of this phase. Open the gate only if the lint has no error."""
    with store.edit() as state:
        phase = state["phase"]
        if phase == "done":
            raise Stop("the spec is complete. There is no gate.")
        if phase == "execute":
            raise Stop("the execute phase has no gate. Use: spec.py wave", 2)
        if phase == "diagnose":
            raise Stop(f"the diagnose phase has no gate. Use: spec.py diagnosed {store.name}", 2)
        if phase == "review":
            return review_gate(store, state)
        if step(state) != "work":
            raise Stop(f"{OPEN_STEP[step(state)]}. READ {phase_file(state)}", 2)
        kinds = outputs(state, phase)
        missing = [store.rel(store.artifact(k)) for k in kinds if not store.artifact(k).is_file()]
        if missing:
            raise Stop(f"MISSING {' '.join(missing)}")
        changed = drift(store, state, skip=kinds)
        if changed:
            raise Stop(
                f"CHANGED {', '.join(c + '.md' for c in changed)}. This phase must not change an approved artifact. "
                f"Restore the file, or run: /sdd:spec sync {store.name}",
                4,
            )
        errors = [f for f in spec_lint.lint(store.dir) if f.file[:-3] in kinds]
        if errors:
            print("\n".join(map(str, errors[:40])))
            print(f"LINT errors={len(errors)}")
            raise Stop("GATE closed. Fix each error, then run the gate again.")
        arts = [state["artifacts"].get(k, {}) for k in kinds]
        if any(x.get("stale") for x in arts) and all(x.get("sha256") == store.digest(k) for k, x in zip(kinds, arts)):
            for k in kinds:
                state["artifacts"][k].pop("stale", None)
                approve_inputs(store, state, k)
            record(store, state, "unchanged", paths=[store.rel(store.artifact(k)) for k in kinds])
            print(f"NO CHANGE {', '.join(kinds)}. The earlier approval stays.")
            after_approval(store, state, kinds)
            print(f"NEXT {state['phase']}. Run: spec.py next {store.name}")
            return
        baseline = first_gate(store, state)
        paths = [store.rel(store.artifact(k)) for k in kinds]
        open_gate(store, state, paths=paths)
        print(f"GATE {phase} {' '.join(paths)}\nLINK {link(store, *(store.artifact(k) for k in kinds))}")
        if phase == "sync":
            print_change(store, state, kinds)
        else:
            print("\n".join(summary(store, kinds)))
        if "bugfix" in kinds and (found := state.get("diagnosis")):
            print(f"CAUSE {found['cause']}")
            if "not_reproduced" in found:
                print(f"NOT REPRODUCED {not_reproduced(found)}")
        print("LINT errors=0")
        print("\n".join(baseline), end="\n" if baseline else "")
        if "requirements" in kinds and phase != "plan":
            for wish in state.get("parked", []):
                print(f"PARKED {wish}. The design decides it")
        if phase not in ("tasks", "sync"):
            print(f"OPTION /sdd:spec analyze {store.name}")
        if "tasks" in kinds and (names := optional_names(store.spec())):
            now_ = next(
                (n for n, c in CHOICES.items() if state.get("optional") and c == chosen(state)), "no answer yet"
            )
            print(
                f"OPTIONAL {now_}. Ask the user to choose: {', '.join(names)}. Recommend none if the test cases cover each "
                f'criterion. Then: spec.py optional {store.name} <{"|".join(names)}> --quote "<exact words>"'
            )
        if "tasks" in kinds:
            print(
                f"MODE {state.get('mode') or 'parallel'}. Ask the user to choose one: "
                f"single (lowest cost, slowest: one implementer for all tasks, in order) | "
                f"serial (medium cost, medium speed: one implementer for up to {SERIAL_MAX} tasks, in order) | "
                f"parallel (highest cost, fastest: one implementer for each task, a wave at a time). "
                f'Then: spec.py mode {store.name} <mode> --quote "<exact words>"'
            )
        print(go_on(store.name))


def print_change(store: Store, state: dict, kinds: list[str]) -> None:
    """The gate of a sync shows what changed in each document, so that no old part goes through unseen."""
    same = [k for k in kinds if state["artifacts"][k]["sha256"] == store.digest(k)]
    diff = change_diff(store, kinds).splitlines()
    print(f"UNCHANGED {', '.join(same)}\n" * bool(same) + "DIFF Show it to the user in a ```diff block")
    print("\n".join(diff[:DIFF_LINES]))
    if len(diff) > DIFF_LINES:
        print(f"MORE {len(diff) - DIFF_LINES} lines. {link(store, store.work / 'reports' / 'change.diff')}")


def not_reproduced(found: dict) -> str:
    return f'The user said: "{found["not_reproduced"]}". The log is {found["log"]}'


def read_facts(store: Store, state: dict) -> None:
    """Take the commands, the standards and the decision records from the notes of the subagents."""
    files = [f for f in notes(store) if f != store.artifact("options")]
    text = "\n".join(f.read_text(encoding="utf-8") for f in files)

    def lines(label: str) -> list[str]:
        return re.findall(rf"^\s*(?:[-*]\s+)?\*\*{label}:?\*\*:?(.*)$", text, re.IGNORECASE | re.MULTILINE)

    def paths(label: str) -> list[str]:
        found = [p for line in lines(label) for p in re.findall(r"`([^`]+)`", line)]
        return [p for p in dict.fromkeys(found) if (store.root / p).is_file()]

    if not test_commands(state) and lines("Test command"):  # a subagent ran each suite and recorded it
        commands = [c for line in lines("Test command") for c in re.findall(r"^\s*`([^`]+)`", line)]
        state["test_commands"] = list(dict.fromkeys(commands))
        state["no_suite"] = not commands and any(
            re.match(r"\s*none\b", line, re.IGNORECASE) for line in lines("Test command")
        )
    if not state.get("start_command"):
        state["start_command"] = next((m[1] for line in lines("Start") if (m := re.match(r"\s*`([^`]+)`", line))), None)
    if state.get("tools", {}) is None and (lines("Tools") or lines("Missing")):
        pairs = [p for line in lines("Tools") for p in re.findall(r"\b(lint|format|types)\b[^`]*`([^`]+)`", line)]
        state["tools"] = {k: [c for kind, c in pairs if kind == k] for k in dict.fromkeys(k for k, _ in pairs)}
        gaps = [g for line in lines("Missing") for g in re.findall(r"`([^`]+)`", line)]
        state["missing"] = [g for g in dict.fromkeys(gaps) if g.split()[-1] in spec_lint.CHECK_KINDS]
        plan_checks(state)
    if lines("Standards"):  # the topics that have a kind of task and no glob, for example the text of a commit
        state["standard_topics"] = [t for line in lines("Standards") for t in re.findall(r"`([a-z0-9-]+)`", line)]
    if step(state) == "work":
        state["standards"] = [store.rel(p / "SKILL.md") for p in standards_skills(store)[:1]]
    if lines("ADRs"):  # the decision records that the change touches
        state["adrs"] = paths("ADRs")


def need_facts(store: Store, state: dict, adrs: bool) -> None:
    read_facts(store, state)
    if not test_commands(state) and not state.get("no_suite"):
        raise Stop(
            "nobody found the test commands. Start spec-explorer with the focus behavior or architecture. "
            f'If you know them, run: spec.py set {store.name} test_command "<command>", one time for each suite. '
            f"For a repository with no suite, run: spec.py set {store.name} test_command none"
        )
    if adrs and "adrs" not in state and (found := find_adrs(store)):
        raise Stop(
            f'no note has the line "**ADRs:** `path`, …" or "**ADRs:** none", but the repository has {len(found)} decision records. '
            "Start spec-explorer with the focus history. It opens each record that the request touches:\n"
            + "\n".join(f"ADR {a}" for a in found)
        )


def first_gate(store: Store, state: dict) -> list[str]:
    """The user sees a suite that fails before any change. Each suite runs one time, at the first gate of the spec."""
    if "understanding" not in state:  # sync opened a done spec
        return []
    need_facts(store, state, adrs="design" in outputs(state, state["phase"]))
    if state["phase"] != next(p for p in FLOWS[state["workflow"]] if p != "diagnose"):
        return []
    runs: list[dict] = (state["baseline"] or {}).get("runs", [])
    if state["baseline"] is None:
        for command in test_commands(state):
            if not runs and state.get("start_command"):
                code, log = run_command(store, state["start_command"], "start")
                runs.append({"command": state["start_command"], "exit": code, "log": store.rel(log), "start": True})
            code, log = run_command(store, command, "baseline")
            runs.append({"command": command, "exit": code, "log": store.rel(log)})
        state["baseline"] = {"exit": max((r["exit"] for r in runs), default=None), "runs": runs}
    more = (
        ['TOOLS nobody recorded them. No note has the line "**Tools:**", so no task runs a lint, format or type check.']
        if state["tools"] is None
        else []
    )
    if not runs:
        text = "BASELINE none. The repository has no test suite yet. The tasks create it, and the last task runs it."
        return [text, *more]
    return more + [
        f"{'START' if r.get('start') else 'BASELINE'} exit={r['exit']} `{r['command']}`"
        + ("" if r["exit"] == 0 else f" LOG {r['log']}. Tell the user that this fails before any change.")
        for r in runs
    ]


# --- the diagnosis of a bugfix


def diagnosis_base(store: Store) -> Path:
    return store.work / "reports" / "diagnose-base.json"


def start_diagnosis(store: Store) -> None:
    """Keep the hash of each file, so that no probe can stay. A second run of the phase keeps the first hashes."""
    if not diagnosis_base(store).is_file():
        diagnosis_base(store).write_text(json.dumps(snapshot(store)), encoding="utf-8")
    for skill in find_verify_skills(store):  # the prompt of spec-e2e, if only the app can show the bug
        print(
            f"REPRODUCE {store.rel(store.work / 'repro' / 'app.md')} SKILL {skill} EVIDENCE {store.rel(store.work / 'evidence' / 'reproduce')}"
        )


def cited(store: Store, text: str) -> bool:
    """The text cites a line that exists."""
    for file, line in re.findall(r"`([^`\s]+):(\d+)(?:-\d+)?`", text):
        path = store.root / file
        if path.is_file() and 0 < int(line) <= len(path.read_text(encoding="utf-8", errors="replace").splitlines()):
            return True
    return False


def read_diagnosis(store: Store, proven: bool = True) -> tuple[dict, list[str]]:
    """The fields of diagnosis.md, and each problem of its form. With no proof, a log or a recording shows the bug."""
    path = store.artifact("diagnosis")
    if not path.is_file():
        raise Stop(f"MISSING {store.rel(path)}")
    text = path.read_text(encoding="utf-8")

    def field(label: str) -> str:
        m = re.search(rf"^\*\*{label}:?\*\*:?[ \t]*(.*)$", text, re.IGNORECASE | re.MULTILINE)
        return m.group(1).strip() if m else ""

    def code(label: str) -> str:
        m = re.search(r"`(.+)`", field(label))
        return m.group(1).strip() if m else ""

    def part(title: str) -> str:
        m = re.search(rf"^## {title}[ \t]*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
        return m.group(1) if m else ""

    found = {
        "cause": field("Cause"),
        "command": code("Red command"),
        "output": code("Red output"),
        "evidence": code("App evidence"),
        "log": code("Log"),
        "tests": re.findall(r"`([^`]+)`", field("Test")) if proven else [],
    }
    shows = ["Red command", "Test", "Red output" if found["command"] else "App evidence"] if proven else ["Log"]
    wanted = ["Symptom", *shows, "Cause", "Proof"]
    problems = [f'no text for "**{k}:**"' for k in wanted if not field(k)]
    if not proven and field("Log") and not (store.root / found["log"]).is_file():
        problems.append("Log needs the path of a file in backticks: the log or the recording of the user")
    if proven and found["command"] and field("Red output") and not found["output"]:
        problems.append("Red output needs the exact text of the failure in backticks")
    if found["cause"] and not cited(store, found["cause"]):
        problems.append("Cause cites no line that exists. Use `file:line`")
    if not re.search(r"^1\. \S", part("Steps"), re.MULTILINE):
        problems.append('no numbered list below "## Steps"')
    rows = [
        [c.strip() for c in re.split(r"(?<!\\)\|", l.strip().strip("|"))]
        for l in part("Hypotheses").splitlines()
        if re.match(r"\s*\|\s*\d+\s*\|", l)
    ]
    results = [r[-1].lower() for r in rows]
    problems += [
        f'the result "{r}" is not one of: {", ".join(PROBED)}' for r in dict.fromkeys(results) if r not in PROBED
    ]
    if proven and "confirmed" not in results:
        problems.append("no hypothesis is confirmed")
    return found, problems


def show_red(store: Store, found: dict) -> tuple[int, Path]:
    """Run the red command two times. Each run must fail with the symptom."""
    for n in (1, 2):
        code, log = run_command(store, found["command"], "diagnose-red")
        if code == 0:
            raise Stop(
                f"NOT RED. In run {n}, the command passes, so it does not show the bug each time. LOG {store.rel(log)}"
            )
        if code in NO_COMMAND:
            raise Stop(f"NOT RED. In run {n}, the command did not run (exit {code}). LOG {store.rel(log)}\n{tail(log)}")
        if (
            found["output"] not in log.read_text(encoding="utf-8", errors="replace").split("\n", 1)[1]
        ):  # line 1 is the command
            raise Stop(
                f"NOT RED. In run {n}, the output does not have the text `{found['output']}`, so this can be a different failure. "
                f"LOG {store.rel(log)}\n{tail(log)}"
            )
    return code, log


def cmd_diagnosed(store: Store, a) -> None:
    """Prove the bug: the red command fails with the symptom, and no probe stays in the code. Then start the next phase.
    With --not-reproduced, the user continues with a log and no proof."""
    quote = words(a.not_reproduced or "")
    state = store.load()
    if state["phase"] != "diagnose":
        raise Stop(f"the phase is {state['phase']}, not diagnose.", 2)
    if not diagnosis_base(store).is_file():
        raise Stop(f"run first: spec.py next {store.name}", 2)
    found, problems = read_diagnosis(store, proven=not quote)
    base = json.loads(diagnosis_base(store).read_text(encoding="utf-8"))
    problems += [f"the test {t} does not exist" for t in found["tests"] if not (store.root / t).is_file()]
    problems += [
        f"the test {t} is not a new file. Write the test in a file of its own" for t in found["tests"] if t in base
    ]

    def left() -> list[str]:
        new = snapshot(store)
        return [
            f"LEFT {f}: it changed in this phase. Remove your probe by hand. Do not use git restore, git checkout or git stash: "
            "they delete the work of the user. If you did not change it, ask the user"
            for f in sorted(set(base) | set(new))
            if base.get(f) != new.get(f) and f not in found["tests"] and f not in a.allow
        ]

    problems += left()
    if problems:
        raise Stop("NOT DIAGNOSED\n" + "\n".join(problems))
    with store.edit() as state:
        need_facts(store, state, adrs=True)
    result = {"cause": found["cause"], "at": stamp(now())}
    if quote:
        result.update(not_reproduced=quote, log=found["log"])
        proof = f"NOT REPRODUCED {not_reproduced(result)}"
    elif found["command"]:
        start_services(store, state)
        code, log = show_red(store, found)
        if problems := left():  # the command itself can write files
            raise Stop("NOT DIAGNOSED\n" + "\n".join(problems))
        result.update(command=found["command"], exit=code, log=store.rel(log))
        proof = f"exit={code} LOG {store.rel(log)}"
    else:
        case = app_report(store, {"evidence": found["evidence"]}, ["R1"])["R1"]
        if case["result"] != "fail":
            raise Stop(f"NOT DIAGNOSED. The result of R1 is {case['result']}, so the app does not show the bug.")
        result["evidence"] = found["evidence"]
        proof = f"EVIDENCE {found['evidence']}"
    moved = []
    for t in dict.fromkeys(found["tests"]):  # the next phases start from the same code as the user has
        target = store.work / "repro" / t
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(store.root / t, target)
        moved.append(store.rel(target))
    with store.edit() as state:
        state["diagnosis"] = {**result, "tests": moved}
        record(store, state, "diagnosed", cause=found["cause"])
        advance(state)
        new = state["phase"]
    print(f"DIAGNOSED {store.name} {proof}\nCAUSE {found['cause']}")
    for m in moved:
        print(f"MOVED {m}")
    print(f"NEXT {new}. Run: spec.py next {store.name}")


def approve_inputs(store: Store, state: dict, kind: str) -> None:
    before = order(state)[: order(state).index(kind)] if kind in order(state) else []
    state["artifacts"][kind]["inputs"] = {b: store.digest(b) for b in before if store.digest(b)}


def after_approval(store: Store, state: dict, kinds: list[str]) -> None:
    if "tasks" in kinds:
        load_tasks(store, state)
    advance(state)


def cmd_approve(store: Store, a) -> None:
    a.quote = words(a.quote)
    if not a.quote:
        raise Stop("--quote must hold the exact words of the user.", 2)
    with store.edit() as state:
        if state["phase"] == "review" and can_skip(state):
            skip_review(store, state, a.quote)
        if state["status"] != "awaiting_approval":
            raise Stop(
                f"no gate is open (phase {state['phase']}, status {state['status']}). Run: spec.py gate {store.name}", 2
            )
        phase = state["phase"]
        need_no_drift(store, state, skip=outputs(state, phase))
        need_decisions(store, state, a.quote)
        approved = {"at": stamp(now()), "quote": a.quote}
        kinds = outputs(state, phase)
        if {k: store.digest(k) for k in kinds} != state["shown"]:
            raise Stop(
                "the artifact changed after the gate opened. "
                f"Run: spec.py gate {store.name}, show it again, and ask again.",
                4,
            )
        need_no_drift(store, state, skip=kinds)
        if "tasks" in kinds and state.get("optional") is None and optional_names(store.spec()):
            raise Stop(
                "the optional tests have no answer. Ask the user, then run: "
                f'spec.py optional {store.name} <choice> --quote "<exact words>"',
                2,
            )
        save_approved(store, kinds)
        for k in kinds:
            before = state["artifacts"].get(k, {})
            same = before.get("sha256") == store.digest(k)  # a document with no change keeps its approval
            state["artifacts"][k] = {"sha256": store.digest(k), "approved": before["approved"] if same else approved}
            approve_inputs(store, state, k)
        if phase == "review":
            state["final_approval"] = approved
        after_approval(store, state, kinds)
        new = state["phase"]
        final = "design" in kinds and design_is_final(state) and state.get("adr") != store.digest("design")
        ask_adr = final and COMPANIONS["design-approach"].is_file()
        if ask_adr:  # one question for each version of the design
            state["adr"] = store.digest("design")
        elif final:
            print("".join(f"{l}\n" for l in recommend(store, ["design-approach"])), end="")
        ask_structure = (
            ask_adr
            and state["workflow"] != "bugfix"
            and not structure(state)
            and answers(store).get("design-approach", {}).get("answer") not in ("yes", "no")
        )
    later = [
        f for f in (state.get("review") or {}).get("findings", []) if f.get("decision", "").startswith("fix later")
    ]
    if new == "done":  # only the artifacts stay
        shutil.rmtree(store.work)
    print(f"APPROVED {phase}")
    if ask_adr:
        for line in design_decisions(store):
            print(line)
        print(
            "ADR Ask the user before the next phase: record these decisions in docs/adr/? "
            "Mark each DECISION in the question: record or skip, and the reason. "
            "Record only a decision that had a real alternative and that is expensive to change. "
            f"On a yes, READ {ADR_SKILL}. Then run next in the same turn"
        )
    if ask_structure:
        print(
            "OFFER design-approach: this design follows the structure that the code has. If no decision record holds it, "
            f"offer that record in the same question. Then: spec.py offer {store.name} --yes|--no design-approach …"
        )
    if new == "done":
        print(f"DONE {store.name}. The plugin made no commit. The changes are in the working tree.")
        if later:
            print(
                f"LATER {len(later)} findings in the last report: {', '.join(f['id'] for f in later)}. "
                f"Ask the user where they go: section 6 of {PHASE_DIR / 'review.md'}"
            )
        return
    print(f"NEXT {new}. Run: spec.py next {store.name}")
    unless = ", unless the user selected a new session" if new == "execute" else ""
    print(f"GO ON Start that phase in the same turn{unless}. The approval is the yes of the user.")


def cmd_reject(store: Store, a) -> None:
    a.note = words(a.note)
    with store.edit() as state:
        if state["status"] != "awaiting_approval":
            raise Stop("no gate is open.", 2)
        phase = state["phase"]
        tasks = list(dict.fromkeys(a.task or []))
        if phase == "review" and not tasks:
            raise Stop("name each task that must change: --task ID. For the findings, use: spec.py decide", 2)
        need_decisions(store, state, a.note)
        n = len(list((store.work / "reports").glob(f"feedback-{phase}-*.md"))) + 1
        path = store.work / "reports" / f"feedback-{phase}-{n}.md"
        path.write_text(a.note + "\n", encoding="utf-8")
        state["status"] = "running"
        if phase == "review":  # a change that no finding has. The decisions use: spec.py decide
            for t in tasks:
                reopen(store, state, t, f"The user said: {a.note}")
            state["phase"], state["wave"] = "execute", None
            state["rework_mode"] = "single"
            review_round(state)["stage"] = "fixing"
        show_marks(store, state)
    if phase == "review":
        print(f"REWORK task {', '.join(tasks)}")
    print(f"FEEDBACK {store.rel(path)}\nNEXT {state['phase']}. Run: spec.py next {store.name}")


def done_options(spec: spec_lint.Spec) -> dict[str, bool]:
    """The optional work of a finished run: its steps have a check mark."""
    props, e2e = optional_work(spec)
    marked = lambda ids: any(
        re.match(r"\s*- \[x\]", line) and any(f" {s}" in line for s in t.optional_steps)
        for t in spec.tasks
        if t.id in ids
        for _, line in t.body
    )
    return {"property": marked(props), "e2e": marked(e2e)}


def rebuild_state(store: Store) -> None:
    """A done spec has no .flow/. Rebuild its state, with the committed artifacts as the approved ones."""
    found = [k for k in ARTIFACTS if store.artifact(k).is_file()]
    if "tasks" not in found:
        raise Stop(f"there is no spec {store.name} in {store.root / '.specs'}.", 2)
    old = store.work / "approved"
    old.mkdir(parents=True)
    for d in ("reports", "extracts", "logs"):
        (store.work / d).mkdir()
    for k in found:  # the version in HEAD is the approved one. Else nothing changed after the run
        head = subprocess.run(
            ["git", "show", f"HEAD:./{store.rel(store.artifact(k))}"],
            cwd=store.root,
            capture_output=True,
            text=True,
            check=False,
        )
        (old / f"{k}.md").write_text(
            head.stdout if head.returncode == 0 else store.artifact(k).read_text(encoding="utf-8"), encoding="utf-8"
        )
    spec = spec_lint.Spec(old)
    last = spec_lint.final_task(spec.tasks)
    verify = (last.fields.get("verify") or "").strip(" `") if last else ""
    start = next((t.start for t in spec.tasks if t.start), None)
    state = {
        "schema": SCHEMA,
        "name": store.name,
        "workflow": "bugfix" if "bugfix" in found else "requirements-first",
        "base_commit": None,
        "test_commands": [verify] if verify else [],
        "start_command": start,
        "baseline": None,
        "phase": "done",
        "status": "done",
        "lease": None,
        "deviations": [],
        "reviews": 0,
        "runs": [],
        "artifacts": {
            k: {
                "sha256": text_digest(k, (old / f"{k}.md").read_text(encoding="utf-8")),
                "approved": {"quote": "the committed spec"},
            }
            for k in found
        },
        "tasks": {
            t.id: {
                "status": "done",
                "attempts": 0,
                "kind": spec_lint.task_kind(t),
                "fingerprint": fingerprint(store, spec, t),
            }
            for t in spec.tasks
        },
        "optional": {**done_options(spec), "quote": "the committed spec"},
        "created": stamp(now()),
        **({"verify_skills": find_verify_skills(store)} if spec.checks else {}),
    }
    store.path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print(f"REOPENED {store.name}. The committed artifacts are the approved ones.")


def cmd_sync(store: Store, a) -> None:
    """Find the first changed artifact. Make each later artifact stale. One gate then covers all of them."""
    with store.edit() as state:
        changed = drift(store, state)
        if not changed:
            print("IN SYNC. No approved artifact changed.")
            return
        if state["lease"] and state["lease"]["expires"] > stamp(now()) and not a.take:
            raise Stop(f"run {state['lease']['run']} holds this spec. If no other session works on it, add --take.", 3)
        docs = order(state)
        old = [k for k in docs if state["artifacts"].get(k, {}).get("stale")]
        first = min([*changed, *old], key=docs.index)
        stale = [k for k in docs[docs.index(first) :] if k in state["artifacts"]]
        for k in stale:
            state["artifacts"][k]["stale"] = True
        flow = FLOWS[state["workflow"]]
        open_ = [
            p for p in flow if p not in ("diagnose", "review") and not set(outputs(state, p)) <= set(state["artifacts"])
        ]
        state["sync"] = {"kinds": stale, "resume": (open_ or ["execute"])[0]}
        state["phase"], state["status"], state["lease"] = "sync", "running", None
        state["reviews"] = 0
        if "review" in state:  # the code changes, so the reports and the fixes of this round do not count
            state["review"].update(stage="none", next="full")
    print(f"CHANGED {' '.join(changed)}\nSTALE {' '.join(stale)}\nNEXT sync. Run: spec.py next {store.name}")


# --- commands: tasks


def fingerprint(store: Store, spec: spec_lint.Spec, task: spec_lint.Task) -> str:
    """A task must run again if its text changes, or a criterion or a case that it cites changes."""
    crits = {c.id: c.text for c in spec.criteria}
    cases = re.findall(r"TC-\d+|P\d+", task.fields.get("design", ""))
    checks = (
        re.findall(r"V\d+", task.fields.get("design", ""))
        if task.fields.get("kind", "").lower() == "verify-app"
        else []
    )
    props = {p: spec.docs["design"].body(s) for p, (s, _) in spec.properties.items()} if "design" in spec.docs else {}
    text = re.sub(r"^(\s*- )\[.\]", r"\1[ ]", task.text, flags=re.MULTILINE)
    return sha(
        json.dumps(
            [
                text,
                [crits.get(i) for i in task.requirements],
                [spec.cases.get(c, (0, None))[1] if c.startswith("TC") else props.get(c) for c in cases]
                + [spec.checks.get(c, (0, None))[1] for c in checks],
            ]
        )
    )


def load_tasks(store: Store, state: dict) -> None:
    spec, old = store.spec(), state["tasks"]
    state["tasks"] = {}
    for t in spec.tasks:
        kind = spec_lint.task_kind(t)
        mark = fingerprint(store, spec, t)
        before = old.get(t.id)
        if before and before["fingerprint"] == mark and before["status"] == "done" and kind not in AFTER_TESTS:
            state["tasks"][t.id] = before
        else:
            # a task that ran before has code already, so its new test can pass at once. An open task keeps the note to correct
            keep = (
                {"again": True}
                if before and before["status"] == "done"
                else {k: before[k] for k in ("again", "rework") if before and k in before}
            )
            state["tasks"][t.id] = {"status": "pending", "attempts": 0, "kind": kind, "fingerprint": mark, **keep}
    show_marks(store, state)


def show_marks(store: Store, state: dict) -> None:
    p = store.artifact("tasks")
    if not p.is_file() or not state["tasks"]:
        return
    lines, current = p.read_text(encoding="utf-8").splitlines(), None
    for i, line in enumerate(lines):
        m = re.match(r"(\s*)- \[.\](\*? )(\d+)\.(\d+)?", line)
        if m and (m.group(1) == "" or m.group(4)):
            current = m.group(3)
            if current in state["tasks"]:
                info = state["tasks"][current]
                mark = " " if info.get("skipped") else MARK[info["status"]]  # a skipped e2e task did not run
                if (
                    re.match(r"\s*- \[.\]\s*\d+\.\d+\*", line)
                    and info["kind"] != "e2e"
                    and not info.get("property_done")
                ):
                    mark = MARK[info["status"]] if info.get("pass") == "property" else " "
                lines[i] = re.sub(r"- \[.\]", f"- [{mark}]", line, count=1)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def reopen(store: Store, state: dict, task: str, note: str) -> None:
    if task not in state["tasks"]:
        raise Stop(f"there is no task {task}.", 2)
    t = state["tasks"][task]
    t.update(status="pending", attempts=0, rework=note)
    for v in state["tasks"].values():
        if v["kind"] in AFTER_TESTS:
            v.update(status="pending", attempts=0)


def repo_files(store: Store) -> list[str]:
    """Each file that Git does not ignore. The specs folder is not part of the code."""
    r = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "-z"],
        cwd=store.root,
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode == 0:
        names = [n for n in r.stdout.split("\0") if n]
    else:
        names = [
            store.rel(p)
            for p in store.root.rglob("*")
            if p.is_file() and not any(x.startswith(".") for x in p.relative_to(store.root).parts)
        ]
    return [n for n in names if not n.startswith(".specs/") and (store.root / n).is_file()]


def snapshot(store: Store) -> dict[str, str]:
    return {n: hashlib.sha256((store.root / n).read_bytes()).hexdigest() for n in repo_files(store)}


def code_hash(files: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def passed_on(state: dict, code: str) -> set[str]:
    """The commands that already passed on exactly this code. A second run of them proves nothing new."""
    last = state.get("passed") or {}
    return set(last["commands"]) if last.get("code") == code else set()


def keep_passed(state: dict, code: str, commands: set[str]) -> None:
    state["passed"] = {"code": code, "commands": sorted(passed_on(state, code) | commands)}


def need_execute(state: dict) -> None:
    if state["phase"] != "execute":
        raise Stop(f"the phase is {state['phase']}, not execute. The tasks need an approved plan first.", 2)


def record_app_run(store: Store, state: dict) -> None:
    """spec-e2e can stop after its report and not run `verified`. The report still counts, above all when a case failed."""
    for t in (state.get("wave") or {}).get("tasks", []):
        info = state["tasks"][t]
        if (
            info["kind"] != "verify-app"
            or info["status"] != "queued"
            or not (store.root / info["evidence"] / "report.json").is_file()
        ):
            continue
        try:
            cmd_verified(store, argparse.Namespace(task=t))
        except Stop as e:
            if e.code == 5 or str(e).startswith("UNDECLARED"):  # the user or the main agent must act first
                raise
            print(str(e).replace(" Stop and report.", ""))


def cmd_wave(store: Store, a) -> None:
    """Check the wave that ended, then print the next one. Run the final task here."""
    while True:
        state = store.load()
        need_execute(state)
        if (state.get("checks") or {}).get("want"):
            first_checks(store, state)
        record_app_run(store, state)
        state = store.load()
        wave = state.get("wave")
        if wave and not wave.get("checked") and all(state["tasks"][t]["status"] == "done" for t in wave["tasks"]):
            cmd_wave_check(store, a)
        ready = start_wave(store)
        if ready is None:  # the plan must change first
            return
        if not ready and store.load()["phase"] == "execute":
            continue  # each task of this wave was skipped, so check it and go on
        if not ready or any(store.load()["tasks"][t]["kind"] != "final" for t in ready):
            return
        for t in ready:  # the final task has no code to write, so it needs no subagent
            cmd_green(store, argparse.Namespace(task=t))


TOOL_OF_LINE = re.compile(r"[\w./@\[\]()+-]*\w\.\w+")


def named_files(store: Store, log: Path) -> set[str]:
    """Each file of the repository that the output of a check names. A tool can give a path from its own folder."""
    text = log.read_text(encoding="utf-8", errors="replace").split("\n", 1)[-1].replace(f"{store.root}/", "")
    words_ = {w.removeprefix("./") for w in TOOL_OF_LINE.findall(re.sub(r"\((\d+),(\d+)\)", r" \1 \2", text))}
    return {f for f in repo_files(store) if any(f == w or f.endswith(f"/{w}") for w in words_ if "." in w[1:])}


def final_checks(store: Store) -> list[tuple[str, str]]:
    last = spec_lint.final_task(store.spec().tasks)
    return [(kind, c) for kind in spec_lint.CHECK_KINDS for c in (last.checks.get(kind, []) if last else [])]


def base_files(store: Store, state: dict) -> set[str]:
    base = state.get("base_commit")
    r = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "-z", base or "HEAD"],
        cwd=store.root,
        capture_output=True,
        text=True,
        check=False,
    )
    return {f for f in r.stdout.split("\0") if f} if base else set()


def first_checks(store: Store, state: dict) -> None:
    """Run each check one time before the change is complete. An old file with an old finding does not stop this spec. A
    tool that this spec adds has no command yet, so its first run comes in a later wave."""
    if not (old := base_files(store, state)) or "project" in state:
        return
    known_ = state["checks"].setdefault("first", {})
    add = {x.split("=")[0].split()[-1] for x in state["checks"]["add"]}
    for kind, command in final_checks(store):
        if command in known_:
            continue
        code, log = run_command(store, command, f"check-{kind}")
        files = sorted(named_files(store, log) & old) if code else []
        if code and not files and kind in add:
            continue
        known_[command] = {"files": files, "broken": bool(code and not files)}
    with store.edit() as now_:
        now_["checks"]["first"] = known_


def changed_files(store: Store, state: dict) -> set[str]:
    """Each file that differs from the base, and each new file."""
    r = subprocess.run(
        ["git", "diff", "--name-only", "-z", state.get("base_commit") or "HEAD"],
        cwd=store.root,
        capture_output=True,
        text=True,
        check=False,
    )
    return {f for f in r.stdout.split("\0") if f} | (set(snapshot(store)) - base_files(store, state))


def run_checks(store: Store, state: dict) -> tuple[str, list[str]]:
    """The lint, format and type checks of the final task. Return (what fails, the lines for the user)."""
    changed = changed_files(store, state)
    bad, notes_ = [], []
    for kind, command in final_checks(store):
        first = ((state.get("checks") or {}).get("first") or {}).get(command, {})
        code, log = run_command(store, command, f"check-{kind}")
        if not code:
            notes_.append(f"CHECK {kind} OK `{command}`")
            continue
        files = named_files(store, log)
        own = files & changed
        if kind == "format":  # an old file with an old form keeps it, so that the diff stays small
            own -= set(first.get("files", []))
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()[1:]
        if own:
            picked = [l for l in lines if any(Path(f).name in l for f in own)] or lines
            bad.append(f"{kind} `{command}` finds {', '.join(sorted(own)[:10])}. LOG {store.rel(log)}")
            bad += [f"  {l.strip()[:200]}" for l in picked[:15]]
        elif not files and not first.get("broken"):
            bad.append(f"{kind} `{command}` exit={code}. LOG {store.rel(log)}")
            bad += [f"  {l.strip()[:200]}" for l in [l for l in lines if l.strip()][-10:]]
        elif files:
            notes_.append(f"CHECK {kind}: {len(files)} old files have findings. This spec did not cause them")
        else:
            notes_.append(f"CHECK {kind}: `{command}` did not run before this spec, and it does not run now")
    return "\n".join(bad), notes_


def can_chain(state: dict, t: str) -> bool:
    info = state["tasks"][t]
    return (
        info["kind"] in ("behavior", "guard")
        and info["status"] == "pending"
        and not info.get("pass")
        and not info.get("rework")
    )


def find_chain(spec: spec_lint.Spec, state: dict, todo: list, first: str) -> list[str]:
    """Tasks in the next waves that change the files of the task before them run in one subagent.

    A task can use the code of each task in an earlier wave. A chain member runs before the other tasks
    of its own wave and while the first wave runs. So a member must not share a top folder with them.
    """
    if not can_chain(state, first):
        return []
    by_id = {t.id: t for t in spec.tasks}
    area = lambda t: {f.split("/")[0] for f in by_id[t].files}
    chain, others = [first], [t for t in todo[0][1] if t != first]
    for _, ids in todo[1:]:
        if len(chain) == CHAIN_MAX:
            break
        nxt = [t for t in ids if set(by_id[t].files) & set(by_id[chain[-1]].files)]
        if len(nxt) != 1 or not can_chain(state, nxt[0]) or any(area(o) & area(nxt[0]) for o in others):
            break
        chain.append(nxt[0])
        others += [t for t in ids if t != nxt[0]]
    return chain if len(chain) > 1 else []


def serial_batch(state: dict, todo: list, limit: int | None = SERIAL_MAX) -> list[str]:
    """The next tasks in wave order, up to the limit. A task of AT_END ends the batch: it runs alone."""
    batch = []
    for _, ids in todo:
        for t in ids:
            if state["tasks"][t]["kind"] in AT_END or len(batch) == limit:
                return batch
            batch.append(t)
    return batch


def chain_of(state: dict, task: str) -> list[str] | None:
    return next((c for c in (state.get("wave") or {}).get("chains", {}).values() if task in c), None)


def chain_hashes(store: Store, spec: spec_lint.Spec, chain: list[str]) -> dict[str, str | None]:
    files = sorted({f for t in spec.tasks if t.id in chain for f in t.files})
    return {
        f: hashlib.sha256((store.root / f).read_bytes()).hexdigest() if (store.root / f).is_file() else None
        for f in files
    }


def save_chain_base(store: Store, spec: spec_lint.Spec, chain: list[str]) -> None:
    """The files of the chain before its next task. Each task must change only its own files."""
    path = store.work / "logs" / f"chain-{chain[0]}.json"
    path.write_text(json.dumps(chain_hashes(store, spec, chain)), encoding="utf-8")


def late_skills(store: Store, state: dict) -> list[str]:
    """Each verify-<app> skill that came after the design. A flow or a sentence of the design names each one."""
    design = store.artifact("design").read_text(encoding="utf-8")
    name = lambda s: re.escape(Path(s).parent.name)
    skipped_ = state.get("app_skipped")
    return [s for s in find_verify_skills(store) if not skipped_ and not re.search(rf"{name(s)}(?![\w-])", design)]


def queue_property_tests(store: Store, state: dict) -> None:
    """The second pass of a task writes its optional property tests, after the code of all required tasks exists."""
    for t in optional_work(store.spec())[0] if chosen(state)[0] else []:
        if not state["tasks"][t].get("property_done"):
            state["tasks"][t].update(status="queued", **{"pass": "property"})


def start_wave(store: Store) -> list[str] | None:
    """Select the next wave and write one extract for each task. Return the tasks that must run, or None if the plan must
    change first."""
    with store.edit() as state:
        need_execute(state)
        need_no_drift(store, state)
        blocked = [t for t, v in state["tasks"].items() if v["status"] == "blocked"]
        if blocked:
            raise Stop(f"BLOCKED task {', '.join(blocked)}. Ask the user. Then: spec.py unblock {store.name} TASK", 5)
        if state.get("wave") and not state["wave"].get("checked"):
            ready = [t for t in state["wave"]["tasks"] if state["tasks"][t]["status"] != "done"]
            wid = state["wave"]["id"]
        else:
            waves = spec_lint.parse_graph(store.spec().docs["tasks"])[2] or []
            left = lambda: [(w, [t for t in ids if state["tasks"][t]["status"] != "done"]) for w, ids in waves]
            todo = [(w, ids) for w, ids in left() if ids]
            if todo and all(state["tasks"][t]["kind"] in AT_END for _, ids in todo for t in ids):
                queue_property_tests(store, state)
                todo = [(w, ids) for w, ids in left() if ids]
            if not todo and (late := late_skills(store, state)):
                print(
                    f"NEW SKILL {' '.join(late)} came after the design. Add its flows to design.md and a verify-app task to "
                    "tasks.md. If the change cannot affect that app, write one sentence in the design that names the skill "
                    f"and gives the reason. Then run: spec.py sync {store.name}"
                )
                return None
            if not todo:
                state["phase"] = "review"
                rv = review_round(state)
                if rv["stage"] == "fixing":  # the user decides if another review runs
                    rv["stage"] = "fixed"
                    path = review_path(store, rv["round"])
                    open_gate(store, state, review=store.rel(path), fixed=True)
                    print(
                        f"ALL TASKS DONE. FIXED review {rv['round']}.\nREAD {PHASE_DIR / 'review.md'}\n"
                        f"SAY **Ready to merge.** The fixes are done, and the full suite passes. {app_note(state)}Report: {link(store, path)}\n{finish_or_review(store)}"
                    )
                    return []
                print(f"ALL TASKS DONE. NEXT review\nREAD {PHASE_DIR / 'review.md'}")
                print_review_briefs(store, state)
                return []
            wid, ready = todo[0]
            spec = store.spec()
            mode = state.get("rework_mode") or state.get("mode") or "parallel"
            batch = serial_batch(state, todo, BATCH[mode]) if mode in BATCH else []
            if len(batch) > 1:  # one implementer does the tasks one after the other
                waves_of = [w for w, ids in todo if set(ids) & set(batch)]
                wid = f"{waves_of[0]}-{waves_of[-1]}" if len(waves_of) > 1 else waves_of[0]
                ready, chains = [batch[0]], {batch[0]: batch}
            else:
                chains = {t: c for t in ready for c in [find_chain(spec, state, todo, t)] if c}
            later = [t for c in chains.values() for t in c[1:]]
            state["wave"] = {"id": wid, "tasks": ready + later, **({"chains": chains} if chains else {})}
            snap = store.work / "logs" / "snapshot.json"
            snap.parent.mkdir(exist_ok=True)
            snap.write_text(json.dumps(snapshot(store)), encoding="utf-8")
            for c in chains.values():
                save_chain_base(store, spec, c)
        print(f"WAVE {wid}")
        chains = state["wave"].get("chains", {})
        later = {t for c in chains.values() for t in c[1:]}
        for t in list(ready):
            kind = state["tasks"][t]["kind"]
            if kind == "e2e" and not chosen(state)[1] or kind == "verify-app" and state.get("app_skipped"):
                state["tasks"][t].update(status="done", skipped=True)
                state["tasks"][t].pop("green", None)
                ready.remove(t)
                print(f"TASK {t} kind={kind} SKIPPED. The user did not want it.")
        for t in ready:
            chain = chains.get(t)
            if chain or t in later:
                chain = chain or next(c for c in chains.values() if t in c)
                rest = [c for c in chain if state["tasks"][c]["status"] != "done"]
                if t != rest[0]:
                    continue  # one line starts the chain, at its first task that is not done
                if state["tasks"][t]["status"] == "pending":
                    state["tasks"][t]["status"] = "queued"
                path, _ = write_extract(store, state, t)  # only this extract: the next one comes after GREEN
                print(f"CHAIN {' '.join(rest)} kind={state['tasks'][t]['kind']} EXTRACT {path} AGENT spec-implementer")
                continue
            if state["tasks"][t]["status"] == "pending":
                state["tasks"][t]["status"] = "queued"
                if state["tasks"][t]["kind"] == "verify-app":
                    new_evidence(store, state, t)
            path, size = write_extract(store, state, t)
            kind = state["tasks"][t]["kind"]
            if kind == "verify-skill":  # it needs the running app and its cases, and the main agent knows both
                print(f"MAIN {t} kind={kind} EXTRACT {path}. Do this task yourself. Start no subagent for it")
                continue
            print(
                f"TASK {t} kind={kind} EXTRACT {path} AGENT {agent_for(kind)}"
                + (f" (long: {size} characters)" if size > EXTRACT_CHARS else "")
            )
        show_marks(store, state)
        return ready


def cmd_mode(store: Store, a) -> None:
    """Record how the tasks run: parallel (one implementer for each task), serial (one for up to 5 tasks) or single (one for all)."""
    a.quote = words(a.quote)
    if not a.quote:
        raise Stop("--quote must hold the exact words of the user.", 2)
    with store.edit() as state:
        if state["phase"] not in PLAN_PHASES:
            raise Stop(f"the phase is {state['phase']}. Choose the mode at the gate of the tasks or during execute.", 2)
        state["mode"] = a.mode
        state["mode_choice"] = {
            "quote": a.quote,
            "at": stamp(now()),
        }  # a gate can be open, so no record: it would replace the gate report
    print(f"MODE {a.mode}. It applies from the next wave.")


def cmd_optional(store: Store, a) -> None:
    """Record which optional tests the user wants. Their tasks run after the required ones."""
    if not words(a.quote):
        raise Stop("--quote must hold the exact words of the user.", 2)
    with store.edit() as state:
        if state["phase"] not in PLAN_PHASES or not store.artifact("tasks").is_file():
            raise Stop(
                f"the phase is {state['phase']}. The user chooses the optional tests at the gate of the tasks.", 2
            )
        if a.choice not in (names := optional_names(store.spec())):
            raise Stop(f"this plan has these choices: {', '.join(names) or 'none, because no step is optional'}.", 2)
        prop, e2e = CHOICES[a.choice]
        state["optional"] = {"property": prop, "e2e": e2e, "quote": words(a.quote), "at": stamp(now())}
    print(f"OPTIONAL {a.choice}. These tests run after the required tasks.")


def cmd_skip_app(store: Store, a) -> None:
    """Record that the user wants no run of the app, in their own words. The report then says so."""
    quote = words(a.quote)
    if not quote:
        raise Stop("--quote must hold the exact words of the user. Never offer this.", 2)
    with store.edit() as state:
        need_execute(state)
        state["app_skipped"] = {"quote": quote, "at": stamp(now())}
        for v in state["tasks"].values():
            if v["kind"] == "verify-app":
                v.update(status="done", skipped=True)
                v.pop("green", None)
        if state["status"] == "blocked" and not any(v["status"] == "blocked" for v in state["tasks"].values()):
            state["status"] = "running"
        show_marks(store, state)
    print(f"SKIPPED the run of the app. The report says it. Run: {TOOL} wave {store.name}")


def app_note(state: dict) -> str:
    return "Not verified in the app. " if state.get("app_skipped") else ""


def write_extract(store: Store, state: dict, task_id: str) -> tuple[str, int]:
    spec = store.spec()
    task = next((t for t in spec.tasks if t.id == task_id), None)
    if not task:
        raise Stop(f"there is no task {task_id}.", 2)
    design = spec.docs["design"]
    refs = [r.strip(" `") for r in re.split(r"[;,]", task.fields.get("design", "")) if r.strip()]
    info = state["tasks"].get(task_id, {})
    if info.get("kind") == "e2e":
        skipped = [] if chosen(state)[1] else [s for s in task.subtasks if s[0] in task.optional_steps]
    elif info.get("pass") == "property":  # the code is done. Only the property tests remain
        skipped = [s for s in task.subtasks if s[0] not in task.optional_steps]
    else:  # the property tests are a second pass
        skipped = [s for s in task.subtasks if s[0] in task.optional_steps]
    left_out = {i for _, title, _ in skipped for i in re.findall(r"\b(?:P\d+|TC-\d+)\b", title)}
    refs = [r for r in refs if r not in left_out]
    crits = [c for c in spec.criteria if c.id in task.requirements]
    out = [
        f"# Task {task.id}: {task.title}",
        "",
        f"Spec: {store.rel(store.dir)}",
        f"Kind: {info.get('kind', 'behavior')}",
        "",
    ]
    out += [re.sub(r"- \[.\]", "-", t) for n, t in task.body if n not in {s[2] for s in skipped}]
    if info.get("pass") == "property":
        out += ["", "This run adds only the optional property tests. The code exists. Do not change it."]
    elif skipped:
        out += [
            "",
            f"This run leaves out the optional step {', '.join(s[0] for s in skipped)}. If the user wants it, it is a later run.",
        ]
    if info.get("kind") == "verify-app":
        return save_extract(store, task_id, out + verify_part(store, state, spec, task))
    if info.get("kind") == "verify-skill":
        return save_extract(store, task_id, out + skill_part(store, state, spec, task))
    out += ["", "## Commands", ""]
    if info.get("kind") == "behavior" and not info.get("pass"):
        out.append(f"- `RED`: `{TOOL} red {store.name} {task_id}`")
    out.append(f"- `GREEN`: `{TOOL} green {store.name} {task_id}`")
    if info.get("rework"):
        out += ["", "## Correct this", "", info["rework"]]
    if info.get("again"):
        out += [
            "",
            "## Changed plan",
            "",
            "This task ran before and the plan changed. Code exists. Change the test first, then the code.",
        ]
    if crits:
        out += ["", "## Criteria", ""] + [f"- {c.id} {c.text}" for c in crits]
    cases = [r for r in refs if r in spec.cases]
    if cases:
        out += ["", "## Test cases", "", "| ID | Seam | Input | Expected | Criteria |", "|---|---|---|---|---|"]
        out += ["| " + " | ".join([c] + spec.cases[c][1]) + " |" for c in cases]
        seams = dict.fromkeys(s for c in cases for s in spec_lint.seams_of(spec.cases[c][1][0], spec.seams))
        out += [""] + [design.lines[spec.seams[s] - 1] for s in seams]
        # The cases use the setup at the start of Test Cases of their flow, or of Testing Strategy
        setups = [spec_lint.flow_setup(design, spec.cases[c][0]) for c in cases]
        testing = design.find(r"testing strategy", (2,))
        if testing:
            first = next((s.line for s in design.children(testing)), testing.end + 1)
            setups.append("\n".join(design.lines[testing.line : first - 1]).strip())
        setup = "\n\n".join(filter(None, dict.fromkeys(setups)))
        out += ["", "## Test setup", "", setup] if setup else []
    seen: set[int] = set()
    info_kind = state["tasks"].get(task_id, {}).get("kind")
    hide_fix = state.get("workflow") == "bugfix" and info_kind == "behavior"  # the test comes before the fix is known
    fix_part: list[str] = []
    for ref in refs:
        if ref in spec.properties:
            found = [spec.properties[ref][0]]
        elif re.fullmatch(r"TC-\d+|S\d+|P\d+", ref):
            continue
        else:
            found = spec_lint.match_sections(design, ref)
        for section in found:
            if section.line in seen:
                continue
            seen.add(section.line)
            part = ["", f"## Design: {section.title}", "", spec_lint.flow_body(design, section)]
            if hide_fix and FIX_PART.search(section.title):
                fix_part += part
            else:
                out += part
    area = design.find(r"design approach", (3,))
    if area and area.line not in seen:  # which folder holds what, and what it can import. The files name the folders
        rules = "\n".join(line for _, line in design.prose(area.line + 1, area.end)).strip()
        out += ["", "## Design approach", "", re.sub(r"\n{3,}", "\n\n", rules)]
    repro = (state.get("diagnosis") or {}).get("tests")
    if hide_fix and repro and not info.get("pass"):
        out += [
            "",
            "## Reproduction test",
            "",
            "This test shows the bug on the old code. If a test case above is the same case, start from it.",
            "",
        ]
        out += [f"- `{t}`" for t in repro]
    if fix_part:
        fix_path = store.work / "extracts" / f"task-{task_id}-fix.md"
        fix_path.parent.mkdir(exist_ok=True)
        fix_path.write_text("\n".join([f"# Task {task.id}: the fix"] + fix_part) + "\n", encoding="utf-8")
        out += [
            "",
            "## Fix",
            "",
            f"The fix is in `{store.rel(fix_path)}`. Read it only after `RED` is accepted. Write the test from the expected behavior, not from the fix.",
        ]
    out += standards_part(store, state, task.files)
    commands = test_commands(state)
    out += ["", "## Full test commands", ""] + (
        [f"- `{c}`" for c in commands] or ["None yet. The last task runs the suites that the tasks create."]
    )
    if info.get("kind") == "setup" and any(Path(f).name == CHECK_FILE for f in task.files):
        plan = [f"- {l.split(' ', 1)[1]}" for l in check_lines(state) if l.startswith("CHECKS_ADD")]
        guide = (
            f"Read `{CHECKS_GUIDE}`. Its folder has `check_file.py`. Add these tools, their settings and the two hooks:"
        )
        out += ["", "## Checks", "", guide, "", *plan]
        if settings := proposed_settings(store):
            out += ["", "Turn on these rules too. The coding standards leave them to the tools:", "", *settings]
    if task.start:
        out += [
            "",
            "## Start command",
            "",
            f"After `GREEN` passes, `spec.py` runs `{task.start}`. It must exit 0. Then `spec.py` runs it before each later verify command.",
        ]
    elif state.get("start_command"):
        out += [
            "",
            f"`spec.py` runs `{state['start_command']}` before each verify command. Do not run it in the verify command.",
        ]
    return save_extract(store, task_id, out)


def verify_part(store: Store, state: dict, spec: spec_lint.Spec, task: spec_lint.Task) -> list[str]:
    """What spec-e2e needs: the skill, the cases and the place of the evidence. No test and no code."""
    info = state["tasks"][task.id]
    cases = {c: spec.checks[c][1] for c in case_ids(task) if c in spec.checks}
    names = dict.fromkeys(c[0] for c in cases.values())
    skills = [p for p in state.get("verify_skills") or find_verify_skills(store) if Path(p).parent.name in names]
    out = [
        "",
        "## Commands",
        "",
        f"- `VERIFIED`: `{TOOL} verified {store.name} {task.id}`",
        f"- `EVIDENCE`: `{info.get('evidence')}`",
    ]
    out += [f"- `SKILL`: `{p}`" for p in skills]
    if info.get("rework"):
        out += ["", "## Correct this", "", info["rework"]]
    out += ["", "## Criteria", ""] + [f"- {c.id} {c.text}" for c in spec.criteria if c.id in task.requirements]
    out += [
        "",
        "## Cases for the running app",
        "",
        "| ID | Skill | Flow | Expected | Criteria |",
        "|---|---|---|---|---|",
    ]
    return out + ["| " + " | ".join([c, *row]) + " |" for c, row in cases.items()]


def skill_folder(task: spec_lint.Task) -> str:
    return next((m[0] for f in task.files if (m := VERIFY_FOLDER.match(f))), "")


def skill_part(store: Store, state: dict, spec: spec_lint.Spec, task: spec_lint.Task) -> list[str]:
    """What the main agent needs to create the verify skill of a new project."""
    return [
        "",
        "## Create the skill",
        "",
        f"- Read `{VERIFY_GUIDE}` and do its sections 1, 3, 4, 5 and 6.",
        f"- The user selected the tool: {planned_skill(state).get('tool') or 'ask the user'}. Do not ask again.",
        f"- The folder is `{skill_folder(task)}/`.",
        "- The features of the map are the flows of the cases below. Prove the most important one.",
        f"- Then run `{TOOL} green {store.name} {task.id}`. It lints the skill.",
        "",
        "## Cases for the running app",
        "",
        *(f"- {c}: {row[1]} → {row[2]}" for c, (_, row) in spec.checks.items()),
    ]


def case_ids(task: spec_lint.Task) -> list[str]:
    return re.findall(r"\bV\d+\b", task.fields.get("design", ""))


def new_evidence(store: Store, state: dict, task: str) -> None:
    """Each run gets an empty folder, so that the evidence of an earlier run cannot prove this one."""
    root = store.work / "evidence"
    folder = root / f"task-{task}-run-{len(list(root.glob(f'task-{task}-run-*'))) + 1}"
    folder.mkdir(parents=True)
    state["tasks"][task]["evidence"] = store.rel(folder)


def save_extract(store: Store, task_id: str, out: list[str]) -> tuple[str, int]:
    text = "\n".join([*out, ""])
    path = store.work / "extracts" / f"task-{task_id}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return store.rel(path), len(text)


def cmd_extract(store: Store, a) -> None:
    path, size = write_extract(store, store.load(), a.task)
    print(f"EXTRACT {path} characters={size}")


def run_command(store: Store, command: str, label: str) -> tuple[int, Path]:
    logs = store.work / "logs"
    logs.mkdir(exist_ok=True)
    n = len(list(logs.glob(f"{label}-*.log"))) + 1
    log = logs / f"{label}-{n}.log"
    minutes = json.loads(store.path.read_text(encoding="utf-8")).get("time_limit", TIME_LIMIT)
    with open(log, "w", encoding="utf-8") as f:
        f.write(f"$ {command}\n")
        f.flush()
        try:
            code = subprocess.run(
                command,
                shell=True,
                cwd=store.root,
                stdout=f,
                stderr=subprocess.STDOUT,
                timeout=minutes * 60,
                check=False,
            ).returncode
        except subprocess.TimeoutExpired:  # a slow command proves nothing about the code
            raise Stop(
                f"TIMEOUT `{command}` did not end in {minutes} minutes. LOG {store.rel(log)}\nThis attempt does not count. "
                f"If the command is only slow, run: spec.py set {store.name} time_limit <minutes>. Then run this command again."
            )
    return code, log


def tail(log: Path, limit: int = 20) -> str:
    """The last lines of the output. The full output stays in the log."""
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()[1:]
    return "\n".join(l[:200] for l in [l for l in lines if l.strip()][-limit:])


def task_of(store: Store, state: dict, task_id: str) -> spec_lint.Task:
    task = next((t for t in store.spec().tasks if t.id == task_id), None)
    if not task or task_id not in state["tasks"]:
        raise Stop(f"there is no task {task_id}.", 2)
    if state["tasks"][task_id]["status"] in ("pending", "blocked"):
        raise Stop(f"task {task_id} is {state['tasks'][task_id]['status']}. It is not in the wave that runs now.", 2)
    return task


def test_hash(store: Store, task: spec_lint.Task) -> dict[str, str]:
    """The hash of each test file that the task names in "tests"."""
    return {f: sha((store.root / f).read_text(encoding="utf-8")) for f in task.tests if (store.root / f).is_file()}


def cmd_red(store: Store, a) -> None:
    """Prove that the new test fails before the code."""
    state = store.load()
    need_execute(state)
    task = task_of(store, state, a.task)
    if state["tasks"][a.task]["kind"] != "behavior" or state["tasks"][a.task].get("pass"):
        raise Stop(
            f"task {a.task} is a {state['tasks'][a.task].get('pass') or state['tasks'][a.task]['kind']} task. It needs no red result. Use green.",
            2,
        )
    tests = test_hash(store, task)
    start_services(store, state)
    if not tests:
        raise Stop(f"RED not accepted. None of the declared test files exists: {', '.join(task.tests)}")
    code, log = run_command(store, task.verify, f"task-{a.task}-red")
    if code == 0:
        raise Stop(
            f"RED not accepted. The test passes before the change. Make it test the new behavior. LOG {store.rel(log)}"
        )
    if code in NO_COMMAND:
        raise Stop(f"RED not accepted. The command did not run (exit {code}). LOG {store.rel(log)}\n{tail(log)}")
    with store.edit() as state:
        state["tasks"][a.task].update(status="red", red={"exit": code, "log": store.rel(log), "tests": tests})
        show_marks(store, state)
    print(
        f"RED {a.task} exit={code} LOG {store.rel(log)}\n{tail(log)}\n"
        "Make sure that the new test ran, and that this is the failure that you expect."
    )
    fix = store.work / "extracts" / f"task-{a.task}-fix.md"
    if fix.is_file():
        print(f"FIX PART {store.rel(fix)}. Read it now, then write the fix.")


def cmd_green(store: Store, a) -> None:
    """Prove that the task is complete. The script runs the verify command, not the agent."""
    state = store.load()
    need_execute(state)
    task = task_of(store, state, a.task)
    info = state["tasks"][a.task]
    if info["kind"] == "verify-app":
        raise Stop(f"task {a.task} has no command. Drive the app, then run: spec.py verified {store.name} {a.task}", 2)
    if (
        info["kind"] == "behavior"
        and not info.get("red")
        and not info.get("rework")
        and not info.get("again")
        and not info.get("pass")
    ):
        raise Stop(f"task {a.task} has no red result. Run: spec.py red {store.name} {a.task}", 2)
    if info["kind"] == "verify-skill":
        return green_skill(store, task)
    absent = [f for f in task.files if not (store.root / f).exists()]
    start_services(store, state)
    tree = code_hash(snapshot(store))
    code, log = run_command(store, task.verify, f"task-{a.task}-green")
    ok = code == 0 and not absent
    same = ok and code_hash(snapshot(store)) == tree  # another implementer can change a file during the run
    findings, check_notes = run_checks(store, state) if ok and info["kind"] == "final" else ("", [])
    ok = ok and not findings
    started = None
    if ok and task.start:  # the service exists now. Later verify commands need it
        scode, slog = run_command(store, task.start, f"task-{a.task}-start")
        started = (scode, slog)
        ok = scode == 0
    chain, undeclared = chain_of(state, a.task), []
    if chain:  # the other files of the chain belong to the other tasks of the chain
        spec = store.spec()
        base = json.loads((store.work / "logs" / f"chain-{chain[0]}.json").read_text(encoding="utf-8"))
        now_hashes = chain_hashes(store, spec, chain)
        own = set(task.files) | {d["file"] for d in state["deviations"] if d["task"] == a.task}
        undeclared = [f for f, h in now_hashes.items() if f not in own and base.get(f) != h]
        ok = ok and not undeclared
    with store.edit() as state:
        info = state["tasks"][a.task]
        info["log"] = store.rel(log)
        if ok:
            before = (info.get("red") or {}).get("tests")
            changed = [t for t, h in test_hash(store, task).items() if before and before.get(t) != h]
            info.update(status="done", green={"exit": code, "log": store.rel(log)}, tests_after_red=changed)
            if same:
                keep_passed(state, tree, {task.verify})
            if task.start:
                state["start_command"] = task.start
            info.pop("rework", None)
            info.pop("again", None)
            if info.pop("pass", None) == "property":
                info["property_done"] = True
        else:
            info["attempts"] += 1
            info["status"] = "blocked" if info["attempts"] >= MAX_ATTEMPTS else "failed"
            if info["status"] == "blocked":
                state["status"] = "blocked"
        show_marks(store, state)
    if ok:
        print(
            "\n".join([f"GREEN {a.task} LOG {store.rel(log)}", tail(log, 5), *check_notes])
            + (f"\nSTART {task.start} (spec.py runs it before each verify command from now)" if task.start else "")
        )
        if chain:
            next_in_chain(store, chain, a.task)
        return
    why = (
        f"the start command `{task.start}` exit={started[0]}. Make it start the service. LOG {store.rel(started[1])}"
        if started and started[0]
        else f"UNDECLARED {', '.join(undeclared)}: a file of another task of the chain. Restore it"
        if undeclared
        else f"declared files are absent: {', '.join(absent)}"
        if absent
        else "the full suite passes, but a check does not. Correct the files of this spec"
        if findings
        else f"exit {code}"
    )
    raise Stop(
        f"NOT GREEN {a.task} attempt {info['attempts']} of {MAX_ATTEMPTS}: {why}. LOG {store.rel(log)}\n{findings or tail(log)}"
        + ("\nBLOCKED. Stop and report." if info["status"] == "blocked" else ""),
        5 if info["status"] == "blocked" else 1,
    )


def green_skill(store: Store, task: spec_lint.Task) -> None:
    """The verify skill of a new project is complete when its lint has no error. An open finding costs no attempt."""
    folder = skill_folder(task)
    code, log = run_command(
        store,
        f'"{sys.executable}" -B "{VERIFY_GUIDE.parent / "scripts" / "verify_lint.py"}" "{folder}"',
        f"task-{task.id}-green",
    )
    if code or f"{folder}/SKILL.md" not in find_verify_skills(store):
        found = log.read_text(encoding="utf-8", errors="replace").splitlines()[1:]
        raise Stop("\n".join([f"NOT GREEN {task.id}: {folder} is not complete. LOG {store.rel(log)}", *found[-20:]]))
    with store.edit() as state:
        state["tasks"][task.id].update(status="done", green={"exit": 0, "log": store.rel(log)})
        state["verify_skills"] = find_verify_skills(store)
        show_marks(store, state)
    print(f"GREEN {task.id} LOG {store.rel(log)}\nRun: {TOOL} wave {store.name}")


def app_report(store: Store, info: dict, wanted: list[str]) -> dict[str, dict]:
    """The report of spec-e2e. Each case needs one result, and a pass or a fail needs evidence of this run."""
    folder = store.root / info["evidence"]
    path = folder / "report.json"
    form = '{"cases": [{"id": "V1", "result": "pass|fail|blocked", "did": "<the actions>", "saw": "<the result>", "evidence": ["<file in the evidence folder>"]}]}'
    if not path.is_file():
        raise Stop(f"MISSING {store.rel(path)}. Its form is {form}")
    try:
        cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
        for c in cases:
            assert c["result"] in ("pass", "fail", "blocked") and isinstance(c["evidence"], list)
            assert all(isinstance(c[k], str) and c[k].strip() for k in ("id", "did", "saw"))
    except BAD_REPORT:
        raise Stop(f"{store.rel(path)} must be {form}. No text can be empty.")
    ids = [c["id"] for c in cases]
    problems = [f"{i} has {ids.count(i) or 'no'} results. Give one" for i in wanted if ids.count(i) != 1]
    problems += [f"{i} is not a case of this task" for i in dict.fromkeys(ids) if i not in wanted]
    for c in cases:
        if c["result"] != "blocked" and not c["evidence"]:
            problems.append(f"{c['id']} has no evidence")
        for e in c["evidence"]:
            f = (folder / str(e)).resolve()
            if not f.is_relative_to(folder.resolve()) or f == path.resolve() or not f.is_file() or not f.stat().st_size:
                problems.append(f"{c['id']}: {e} is not a file with content in {info['evidence']}")
    if problems:
        raise Stop("NOT VERIFIED. The report is not complete. This attempt does not count.\n" + "\n".join(problems))
    return {c["id"]: c for c in cases}


def task_of_case(store: Store, state: dict, spec: spec_lint.Spec, case: str) -> str | None:
    """The last behavior task that covers a criterion of the case. Its code made the flow complete."""
    crits = set(re.findall(spec_lint.ID, spec.checks[case][1][3]))
    waves = spec_lint.parse_graph(spec.docs["tasks"])[2] or []
    code = [t for _, ids in waves for t in ids if state["tasks"].get(t, {}).get("kind") == "behavior"]
    cover = {t.id for t in spec.tasks if crits & set(t.requirements)}
    return next((t for t in reversed(code) if t in cover), code[-1] if code else None)


def cmd_verified(store: Store, a) -> None:
    """Check the report of spec-e2e. A failed case opens the task that owns its criterion."""
    state = store.load()
    need_execute(state)
    task = task_of(store, state, a.task)
    if state["tasks"][a.task]["kind"] != "verify-app":
        raise Stop(
            f"task {a.task} is a {state['tasks'][a.task]['kind']} task. Use: spec.py green {store.name} {a.task}", 2
        )
    if state["tasks"][a.task]["status"] == "done":
        raise Stop(f"task {a.task} is done already.", 2)
    report = app_report(store, state["tasks"][a.task], case_ids(task))
    path = f"{state['tasks'][a.task]['evidence']}/report.json"
    failed, stopped = ([c for c in report.values() if c["result"] == r] for r in ("fail", "blocked"))
    absent = [f for f in task.files if not (store.root / f).exists()]
    if not failed and not stopped and absent:
        raise Stop(f"NOT VERIFIED. Declared files are absent: {', '.join(absent)}. This attempt does not count.")
    before = json.loads((store.work / "logs" / "snapshot.json").read_text(encoding="utf-8"))
    after = snapshot(store)
    allowed = {*task.files, *(d["file"] for d in state["deviations"])}
    dirty = sorted(f for f in before.keys() | after.keys() if before.get(f) != after.get(f) and f not in allowed)
    if dirty:  # a failure starts a new wave, so its check would not see these files
        raise Stop(
            f"UNDECLARED {', '.join(dirty)} changed while the app ran. Restore each file, then run this command again. This attempt does not count."
        )
    lines = [f"  {c['id']} {c['result']}: {c['did']} → {c['saw']}" for c in failed + stopped]
    with store.edit() as state:
        info, spec = state["tasks"][a.task], store.spec()
        info["log"] = path
        if not failed and not stopped:
            info.update(status="done", green={"exit": 0, "log": path})
            info.pop("rework", None)
            info.pop("again", None)
        owners: dict[str, list[dict]] = {}
        for c in failed:
            owners.setdefault(task_of_case(store, state, spec, c["id"]) or "", []).append(c)
        attempts = info["attempts"] + bool(failed)
        if stopped and not failed or "" in owners:  # only the user can start the app, or no task has code to correct
            info["status"] = state["status"] = "blocked"
        elif failed:
            for t, cases in owners.items():
                notes = [
                    f"- {c['id']}: {spec.checks[c['id']][1][1]}\n  Expected: {spec.checks[c['id']][1][2]}\n  Did: {c['did']}\n  Saw: {c['saw']}"
                    for c in cases
                ]
                reopen(
                    store,
                    state,
                    t,
                    "\n".join(
                        [
                            f"The running app failed. Evidence: {path}. Write a test that shows the defect first, then correct the code.",
                            *notes,
                        ]
                    ),
                )
                if attempts >= MAX_ATTEMPTS:
                    state["tasks"][t].update(status="blocked", attempts=attempts, log=path)
                    state["status"] = "blocked"
            info["attempts"] = attempts  # reopen starts the count again
            state["wave"], state["rework_mode"] = None, "single"  # one implementer corrects the app
        show_marks(store, state)
    if not failed and not stopped:
        print(f"VERIFIED {a.task} cases={len(report)} EVIDENCE {path}")
        return
    if state["status"] == "blocked":
        where = a.task if stopped and not failed or "" in owners else ", ".join(owners)
        raise Stop("\n".join([f"BLOCKED task {where}. REPORT {path}", *lines, "Stop and report."]), 5)
    raise Stop(
        "\n".join(
            [
                f"VERIFY FAILED {a.task} attempt {attempts} of {MAX_ATTEMPTS}. REPORT {path}",
                *lines,
                f"REWORK task {', '.join(owners)}. Then the full suite and this task run again. Stop and report.",
            ]
        )
    )


def next_in_chain(store: Store, chain: list[str], task: str) -> None:
    """Give the next extract only after GREEN, so that the agent does not write the code of a later task."""
    save_chain_base(store, store.spec(), chain)
    with store.edit() as state:
        rest = [t for t in chain[chain.index(task) + 1 :] if state["tasks"][t]["status"] != "done"]
        if not rest:
            print("CHAIN DONE. Report.")
            return
        if state["tasks"][rest[0]]["status"] == "pending":
            state["tasks"][rest[0]]["status"] = "queued"
        path, _ = write_extract(store, state, rest[0])
        show_marks(store, state)
    print(
        f"NEXT {rest[0]} kind={state['tasks'][rest[0]]['kind']} EXTRACT {path}\nRead it, then start again at step 1 for task {rest[0]}."
    )


def in_log(path: str, text: str) -> bool:
    """A log can name a file from a subfolder, such as tests/x.tsx after cd frontend."""
    parts = path.split("/")
    return any(re.search(r"(^|[^\w.-])" + re.escape("/".join(parts[i:])) + r"\b", text) for i in range(len(parts)))


def suspects(
    store: Store, state: dict, by_id: dict, wave_tasks: list[str], changed: set[str], failed: list[str], log: Path
) -> list[str]:
    """The cause of a regression is a task of this wave. A changed file in the log names it. Else each task that changed a file."""
    text = log.read_text(encoding="utf-8", errors="replace")
    owner = {f: t for t in wave_tasks if t in by_id for f in by_id[t].files}
    owner.update({d["file"]: d["task"] for d in state["deviations"] if d["task"] in wave_tasks})
    named = {}
    for f in sorted(changed):
        if f in owner and in_log(f, text):
            named.setdefault(owner[f], []).append(f"{f} is in the log")
    if not named:
        for f in sorted(changed):
            if f in owner:
                named.setdefault(owner[f], []).append(f"changed {f}")
        if len(named) > 1:
            named = {
                t: v for t, v in named.items() if t not in failed
            } or named  # a task rarely breaks its own green test
    out = []
    for t, why in named.items():
        path, _ = write_extract(store, state, t)
        kind = state["tasks"][t]["kind"]
        out.append(f"SUSPECT TASK {t} kind={kind} EXTRACT {path} AGENT {agent_for(kind)} ({'; '.join(why[:3])})")
    return out


def cmd_wave_check(store: Store, a) -> None:
    """After a wave: each verify command still passes, and only declared files changed."""
    state = store.load()
    need_execute(state)
    wave = state.get("wave")
    if not wave:
        raise Stop("no wave ran.", 2)
    waiting = [t for t in wave["tasks"] if state["tasks"][t]["status"] != "done"]
    if waiting:
        raise Stop(f"not done: task {', '.join(waiting)}", 1)
    spec = store.spec()
    by_id = {t.id: t for t in spec.tasks}
    problems = []
    commands: dict[str, list[str]] = {}
    for t, v in state["tasks"].items():
        if v["status"] == "done" and t in by_id and by_id[t].verify and not v.get("skipped"):
            commands.setdefault(by_id[t].verify, []).append(t)
    before = json.loads((store.work / "logs" / "snapshot.json").read_text(encoding="utf-8"))
    after = snapshot(store)
    own = tuple(f"{skill_folder(by_id[t])}/" for t in wave["tasks"] if state["tasks"][t]["kind"] == "verify-skill")
    changed = {f for f in before.keys() | after.keys() if before.get(f) != after.get(f) and not f.startswith(own)}
    if all(state["tasks"][t]["kind"] in ("verify-app", "verify-skill") for t in wave["tasks"]) and not changed - {
        f for t in wave["tasks"] for f in by_id[t].files
    }:
        commands = {}  # the full suite passed just before, and the code is the same
    tree, known = code_hash(after), len(commands)
    commands = {c: ids for c, ids in commands.items() if c not in passed_on(state, tree)}
    known -= len(commands)
    if commands:
        start_services(store, state)
    good = set()
    for command, ids in commands.items():
        code, log = run_command(store, command, f"wave-{wave['id']}")
        if not code:
            good.add(command)
        else:
            problems.append(f"REGRESSION task {', '.join(ids)} exit={code} LOG {store.rel(log)}\n{tail(log)}")
            problems += suspects(store, state, by_id, wave["tasks"], changed, ids, log)
    if good and code_hash(snapshot(store)) == tree:
        with store.edit() as state:
            keep_passed(state, tree, good)
    declared = {f for t in wave["tasks"] for f in by_id[t].files} | {d["file"] for d in state["deviations"]}
    for f in sorted(changed - declared):
        problems.append(f"UNDECLARED {f} changed, but no task of wave {wave['id']} declares it.")
    if problems:
        raise Stop(
            "\n".join(problems)
            + "\nFor an undeclared file: restore it, or record why the task needs it. A file that a build "
            "or a test run makes belongs in .gitignore. "
            f'spec.py allow {store.name} TASK FILE "reason"'
        )
    with store.edit() as state:
        state["wave"]["checked"] = True
        record(store, state, "wave", wave=wave["id"], tasks=wave["tasks"])
    print(f"WAVE {wave['id']} OK files={len(changed)} commands={len(commands)} already_passed={known}")


def cmd_allow(store: Store, a) -> None:
    with store.edit() as state:
        state["deviations"].append({"task": a.task, "file": a.file, "reason": a.reason})
    print(f"ALLOWED {a.file} for task {a.task}. The last gate shows it.")


def cmd_unblock(store: Store, a) -> None:
    with store.edit() as state:
        if state["tasks"].get(a.task, {}).get("status") != "blocked":
            raise Stop(f"task {a.task} is not blocked.", 2)
        info = state["tasks"][a.task]
        info.update(status="queued", attempts=0)
        if a.note:  # the failure of the running app stays, because the note of the user can be only "try again"
            info["rework"] = (
                f"{info['rework']}\n\nThe user said: {a.note}"
                if info.get("rework", "").startswith("The running app failed")
                else a.note
            )
        for v in state["tasks"].values():
            if v["kind"] == "verify-app":
                v["attempts"] = 0
        if info["kind"] == "verify-app":
            new_evidence(store, state, a.task)
        if not any(t["status"] == "blocked" for t in state["tasks"].values()):
            state["status"] = "running"
        show_marks(store, state)
        write_extract(store, state, a.task)
    print(f"UNBLOCKED {a.task}. Start {agent_for(info['kind'])} again.")


# --- commands: review

AXES = ("spec", "standards")
SEVERITY = {
    "P0": ("🔴", "Critical"),
    "P1": ("🟠", "High"),
    "P2": ("🟡", "Medium"),
    "P3": ("🔵", "Low"),
    "P4": ("⚪", "Nit"),
}
LEVELS = {
    1: "said so",
    2: "pointed at the line",
    3: "showed the bad case cannot happen",
    4: "ran it",
    5: "reproduced it in the app",
}
STANDARD_FILES = [
    "AGENTS.md",
    "CLAUDE.md",
    "CODING_STANDARDS.md",
    "CONTRIBUTING.md",
    "STYLE.md",
    "STYLEGUIDE.md",
    "README.md",
    ".github/copilot-instructions.md",
    ".editorconfig",
]  # README.md: its Key conventions
STANDARD_GLOBS = [
    ".cursor/rules/*",
    ".kiro/steering/*.md",
    "docs/**/*standard*.md",
    "docs/**/*style*.md",
    "docs/**/*convention*.md",
    "docs/**/*guideline*.md",
    "*/AGENTS.md",
    "*/*/AGENTS.md",
    "*/CLAUDE.md",
]
SKILL_FOLDERS = (".claude/skills", ".agents/skills", ".github/skills")


def standards_skills(store: Store) -> list[Path]:
    """The folder of the coding-standards skill of each harness."""
    folders = [store.root / folder / "coding-standards" for folder in SKILL_FOLDERS]
    return [p for p in folders if (p / "SKILL.md").is_file()]


def standard_rules(store: Store, state: dict, files: Collection[str]) -> tuple[str, list[str]]:
    """(the folder of the rules, one line for each rule that matches the files). steering.py knows the globs. A skill
    that a person wrote can have no rules/ folder, so the agent reads its SKILL.md."""
    script = STEERING_SKILL.parent / "scripts" / "steering.py"
    for skill in standards_skills(store):
        if not (skill / "rules" / "_topics.md").is_file() or not script.is_file():
            continue
        command = [sys.executable, "-B", str(script), "rules", str(skill), "--files", *files]
        command += ["--topics", *state.get("standard_topics", [])]
        r = subprocess.run(command, cwd=store.root, capture_output=True, text=True, check=False)
        found = [l.removeprefix("RULE ") for l in r.stdout.splitlines() if l.startswith("RULE ")]
        return store.rel(skill / "rules"), found
    return "", []


def standards_part(store: Store, state: dict, files: Collection[str]) -> list[str]:
    """Only the rules that match the files of the task, so that the extract stays small."""
    if not state.get("standards"):
        return []
    folder, rules = standard_rules(store, state, files)
    if not folder:
        text = f"Obey the rules of `{state['standards'][0]}` that apply to your files."
        return ["", "## Standards", "", text]
    if not rules:
        return []
    text = f"Obey each rule. `{folder}/<ID>.md` has the reason and the examples. Open it if a rule is not clear."
    return ["", "## Standards", "", text, "", *(f"- {r}" for r in rules)]


def proposed_settings(store: Store) -> list[str]:
    """The part "Lint and format" of checks.md, which spec-steering writes for a new project."""
    file = store.dir / PROPOSALS
    text = file.read_text(encoding="utf-8") if file.is_file() else ""
    part = re.search(r"^## Lint and format[ \t]*\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    return [l for l in (part[1] if part else "").splitlines() if l.startswith("- ")]


def standards_sources(store: Store) -> list[str]:
    """Each file of the repository that tells how to write code. The rule files are on RULE lines, not here."""
    found = [skill / "SKILL.md" for skill in standards_skills(store)]
    found += [store.root / f for f in STANDARD_FILES]
    own = set(repo_files(store))
    for pattern in STANDARD_GLOBS:
        found += [p for p in sorted(store.root.glob(pattern)) if store.rel(p) in own]
    return list(dict.fromkeys(store.rel(p) for p in found if p.is_file()))


def review_round(state: dict) -> dict:
    return state.setdefault("review", {"round": 0, "stage": "none"})


def review_path(store: Store, n: int) -> Path:
    return store.dir / "reviews" / f"review-{n}.md"


def is_blocker(f: dict) -> bool:
    """The quality bar: only a P0 or a P1 finding stops the merge, and it names its reason."""
    return f["severity"] in ("P0", "P1")


def finish_or_review(store: Store) -> str:
    return (
        f"Ask the user: finish (recommended), or another full review.\n"
        f'Finish: spec.py approve {store.name} --quote "<exact words>"\nAnother review: spec.py review {store.name}'
    )


def settle_later(store: Store, state: dict) -> None:
    """The findings with no decision become later work. The next review does not report them again."""
    rv = state["review"]
    rest = [f for f in rv["findings"] if not f.get("decision")]
    for f in rest:
        f["decision"] = LATER
    if rest:
        write_report(store, state)
    remember(state)
    rv["stage"] = "decided"


def remember(state: dict) -> None:
    """Each finding that the user does not fix now, for the briefs of the next reviews."""
    rv = state["review"]
    rv["known"] = rv.get("known", []) + [
        f"[R{rv['round']} {f['id']}] {f['where']}: {f['title']}. Decision: {f['decision']}"
        for f in rv["findings"]
        if not f["decision"].startswith(("fix, ", "fix (", "open"))
    ]


def can_skip(state: dict) -> bool:
    """A review that runs after a complete one. The user can finish with no report of it."""
    rv = review_round(state)
    return state["status"] == "running" and rv["stage"] == "briefed" and bool(rv.get("skip"))


def skip_review(store: Store, state: dict, quote: str) -> None:
    rv = review_round(state)
    path = review_path(store, rv["round"] - 1)
    if path.is_file():
        text = path.read_text(encoding="utf-8").rstrip()
        path.write_text(
            f"{text}\n\n**Review {rv['round']}:** did not run to its end. The user said: {quote}\n", encoding="utf-8"
        )
    rv.update(stage="decided", findings=[])
    open_gate(store, state, skipped=f"review-{rv['round']}")


def code_tree(store: Store) -> str | None:
    """The present code as a Git tree, so that the check of the fixes can show the changed lines. It makes no commit, and
    it does not change the index of the user."""
    index = store.work / "logs" / "review.index"

    def git(*args: str) -> str:
        env = {**os.environ, "GIT_INDEX_FILE": str(index)} if args[0] != "rev-parse" else None
        r = subprocess.run(["git", *args], cwd=store.root, capture_output=True, text=True, check=True, env=env)
        return r.stdout.strip()

    try:
        own = store.root / git("rev-parse", "--git-path", "index")
        if own.is_file():
            shutil.copy(own, index)
        git("add", "-A", "--", ".", ":(exclude).specs")
        return git("write-tree")
    except OSError, subprocess.CalledProcessError:
        return None
    finally:
        index.unlink(missing_ok=True)


def review_scope(store: Store, state: dict) -> list[str]:
    """The diff commands. The fixed point must resolve, and the diff must not be empty."""
    base = state.get("base_commit")
    pathspec = "-- . ':(exclude).specs'"
    if not base:
        return [
            f"NEW git ls-files --others --exclude-standard {pathspec}",
            "BASE none: the repository had no commit. Review each file of the change.",
        ]
    r = subprocess.run(
        ["git", "rev-parse", "--verify", f"{base}^{{commit}}"],
        cwd=store.root,
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode:
        raise Stop(f"BASE {base} is not a commit. Run: spec.py set {store.name} base_commit <ref>", 2)
    diff = subprocess.run(
        ["git", "diff", "--merge-base", base, "--name-only", "--", ".", ":(exclude).specs"],
        cwd=store.root,
        capture_output=True,
        text=True,
        check=False,
    )
    new = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "--", ".", ":(exclude).specs"],
        cwd=store.root,
        capture_output=True,
        text=True,
        check=False,
    )
    if not (diff.stdout.strip() or new.stdout.strip()):
        raise Stop(
            f"the diff since {base} is empty. Name another fixed point: spec.py set {store.name} base_commit <ref>", 2
        )
    return [
        f"BASE {base}",
        f"DIFF git diff --merge-base {base} {pathspec}",
        f"NEW git ls-files --others --exclude-standard {pathspec}",
        f"COMMITS git log --oneline {base}..HEAD",
    ]


def write_review_briefs(store: Store, state: dict) -> list[Path]:
    """One brief for each axis. Each spec-reviewer starts with a fresh context and reads only its brief. The first review
    is full. The review after the fix of a blocker is a check: the Spec axis only, the changed lines only."""
    rv = review_round(state)
    if rv["stage"] != "briefed":
        kind = rv.pop("next", "full")
        rv.update(round=rv["round"] + 1, stage="briefed", findings=[], kind=kind, skip=rv.pop("asked", kind == "check"))
        state.pop("rework_mode", None)
    n, check = rv["round"], rv.get("kind") == "check"
    scope = review_scope(store, state)
    logs = store.work / "logs"
    logs.mkdir(exist_ok=True)
    snap, tree = snapshot(store), code_tree(store)
    before = logs / f"review-{n - 1}-snapshot.json"
    changed = []
    if n > 1 and before.is_file():
        old = json.loads(before.read_text(encoding="utf-8"))
        changed = sorted(f for f in set(old) | set(snap) if old.get(f) != snap.get(f))
    (logs / f"review-{n}-snapshot.json").write_text(json.dumps(snap), encoding="utf-8")
    trees = rv.setdefault("trees", {})
    if tree:
        trees[str(n)] = tree
    old_tree = trees.get(str(n - 1))
    if check and tree and old_tree:
        scope = [f"DIFF git diff {old_tree} {tree} -- . ':(exclude).specs'"]
    paths = []
    for axis in review_axes(state):
        lines = [
            f"SPEC {store.name} WORKFLOW {state['workflow']} PHASE review AXIS {axis} ROUND {n} KIND {'check' if check else 'full'}",
            f"TOOL {TOOL}",
            *scope,
        ]
        if axis == "spec":
            files = [store.artifact(k) for k in ["interview", "diagnosis"] + order(state)]
            lines.append(f"IN {' '.join(store.rel(f) for f in files if f.is_file())}")
            lines += [f"EVIDENCE {p}" for p in app_reports(state)]
            lines += [f"TEST_CHANGED {f} (task {t}, after its red result)" for t, f in changed_tests(state)]
            lines += [f"NOT_VERIFIED {app_note(state)}The user wants no run of the app"] * bool(app_note(state))
        else:
            lines.append(f"SOURCES {' '.join(standards_sources(store)) or 'none'}")
            folder, rules = standard_rules(store, state, changed_files(store, state))
            lines += [f"RULES {folder}"] * bool(folder) + [f"RULE {r}" for r in rules]
            lines += shared(state)
            lines += [*route("SECURITY"), *route("DEVSECOPS")]
            lines.append(f"SMELLS {SKILL / 'templates' / 'smells.md'}")
        if n > 1 and review_path(store, n - 1).is_file():
            lines.append(f"PREVIOUS {store.rel(review_path(store, n - 1))}")
            lines.append(f"CHANGED {' '.join(changed) or 'none'} (since review {n - 1})")
        lines += [f"KNOWN {k}" for k in rv.get("known", [])]
        lines += [f"TEST {c}" for c in test_commands(state)]
        if state.get("start_command"):
            lines.append(f"START {state['start_command']}")
        lines.append(f"OUT {store.rel(store.work / 'reports' / f'review-{n}-{axis}.json')}")
        lines.append("REPORT Your last message is the four report lines of your instructions, and no other text.")
        path = store.work / f"brief-review-{axis}.md"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        paths.append(path)
    return paths


def review_axes(state: dict) -> tuple[str, ...]:
    return AXES[:1] if state["review"].get("kind") == "check" else AXES


def app_reports(state: dict) -> list[str]:
    return [
        v["green"]["log"]
        for v in state["tasks"].values()
        if v["kind"] == "verify-app" and v["status"] == "done" and v.get("green")
    ]


def changed_tests(state: dict) -> list[tuple[str, str]]:
    """Each test file that changed after its red result, with its task. A new skip there is a finding."""
    return [(t, f) for t, v in state["tasks"].items() for f in v.get("tests_after_red", [])]


def print_review_briefs(store: Store, state: dict) -> None:
    paths = write_review_briefs(store, state)
    print(
        f"REVIEW round {state['review']['round']} {state['review'].get('kind', 'full')}. Start one spec-reviewer for each BRIEF line, in parallel, in one message."
    )
    for p in paths:
        print(f"BRIEF {store.rel(p)}")
    if state["review"].get("skip"):
        print(f'If the user wants no such review: spec.py approve {store.name} --quote "<exact words>"')


PLACE = r"(?![/~]|\.\.?/)[^\s:][^:\n]*:\d+(?:-\d+)?"  # <path>:<line> or <path>:<start>-<end>, from the repository root
BLOCKER = re.compile(r"(flow|data|security|build): \S.*")  # the reason that stops the merge, and where it shows
LATER = "fix later: below the quality bar"


def is_command(fix: str) -> bool:
    """A fix that changes no line of a file, for example $ git add -f <file>."""
    return bool(re.match(r"\$ \S", str(fix).strip()))


def form_errors(f: dict) -> list[str]:
    """The rules of the report template that a script can check in one finding."""
    out = []
    if not f["description"]:
        out.append("description has no location")
    for d in f["description"]:
        if not re.fullmatch(PLACE, d["where"]):
            out.append(f'"{d["where"]}" is not <path>:<line> or <path>:<start>-<end> from the repository root')
        if not d["note"].strip() or "\n" in d["note"].strip():
            out.append(f"the note of {d['where']} must be one line of text")
    if not (is_command(f["fix"]) or re.search(rf"^// {PLACE}\s*$", f["fix"], re.MULTILINE)):
        out.append("fix has no line // <path>:<start>-<end> above its hunk, and it is not a $ <command>")
    reason = str(f.get("blocker") or "")
    if is_blocker(f) and not BLOCKER.fullmatch(reason):
        out.append(
            'blocker must be "flow: <the item of Success Criteria>", "data: <what>", "security: <what>" or "build: <what>". '
            "With no such reason, the severity is P2 or lower"
        )
    if reason and not is_blocker(f):
        out.append("a finding with a blocker is P0 or P1")
    if f.get("same_as") and not re.fullmatch(r"R\d+ P\d-\d+", str(f["same_as"])):
        out.append('same_as must name an earlier finding, for example "R1 P1-2"')
    return out


def axis_report(store: Store, n: int, axis: str) -> dict:
    path = store.work / "reports" / f"review-{n}-{axis}.json"
    if not path.is_file():
        raise Stop(
            f"MISSING {store.rel(path)}. Start spec-reviewer with {store.rel(store.work / f'brief-review-{axis}.md')}."
        )
    form = (
        '{"axis": "spec|standards", "does": "…", "safe_because": {"fact": "…", "level": 1-5 or 0 if unproven, "proof": "…"}, '
        '"findings": [{"severity": "P0-P4", "title": "…", "task": "3", "where": "file:line", '
        '"description": [{"where": "file:line", "note": "…"}], "impact": "…", "blocker": "flow|data|security|build: …" for P0 and P1, "level": 1-5, "ran": "…", "proof": "…", "fix": "<diff>", "new": true, "same_as": "R1 P1-2"}], "cleared": ["…"], "before_merge": "…"}'
    )
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
        assert body["axis"] == axis and isinstance(body["findings"], list) and isinstance(body.get("cleared", []), list)
        assert isinstance(body["safe_because"], dict) and {"fact", "level"} <= set(body["safe_because"])
        for f in body["findings"]:
            assert {
                "severity",
                "title",
                "task",
                "where",
                "description",
                "impact",
                "level",
                "ran",
                "proof",
                "fix",
            } <= set(f)
            assert f["severity"] in SEVERITY and int(f["level"]) in LEVELS
            assert isinstance(f["description"], list) and all(
                isinstance(d["where"], str) and isinstance(d["note"], str) for d in f["description"]
            )
            assert isinstance(f["impact"], str) and isinstance(f["fix"], str)
    except BAD_REPORT:
        raise Stop(f"{store.rel(path)} must be {form}")
    errors = [f'- {f["severity"]} "{f["title"]}": {e}.' for f in body["findings"] for e in form_errors(f)]
    if errors:
        raise Stop(
            "\n".join(
                [
                    f"FORM {store.rel(path)}. Give these lines to the spec-reviewer of this axis. It corrects the file.",
                    *errors,
                ]
            )
        )
    return body


def places(where: str) -> list[tuple[str, int, int]]:
    """Each file:line or file:start-end in a finding."""
    return [(p, int(a), int(b or a)) for p, a, b in re.findall(r"([\w./\[\]@()-]+):(\d+)(?:-(\d+))?", str(where))]


def same_place(a: dict, b: dict) -> bool:
    return any(p == q and s <= e2 and s2 <= e for p, s, e in places(a["where"]) for q, s2, e2 in places(b["where"]))


def merged(found: list[dict]) -> list[dict]:
    """Two axes can find one bug. A finding of the other axis at the same place joins the more severe finding."""
    out: list[dict] = []
    for f in found:
        twin = next(
            (
                g
                for g in out
                if g["axis"] != f["axis"]
                and not any(x["axis"] == f["axis"] for x in g.get("also", []))
                and same_place(g, f)
            ),
            None,
        )
        if not twin:
            out.append(f)
            continue
        lead, other = (f, twin) if f["severity"] < twin["severity"] else (twin, f)  # the more severe finding leads
        out[out.index(twin)] = lead
        lead["also"] = [{k: other[k] for k in ("axis", "severity", "title", "description")}]
        lead["level"] = max(int(lead["level"]), int(other["level"]))
        lead["new"] = bool(lead.get("new") or other.get("new"))
    return out


def numbered(reports: dict[str, dict]) -> list[dict]:
    """All findings, P0 to P4, with an ID in each severity. In one severity, the Spec axis comes first."""
    found = merged([dict(f, axis=axis, task=str(f["task"])) for axis in reports for f in reports[axis]["findings"]])
    found.sort(key=lambda f: f["severity"])  # a stable sort keeps the axis order
    count: dict[str, int] = {}
    for f in found:
        count[f["severity"]] = count.get(f["severity"], 0) + 1
        f["id"] = f"{f['severity']}-{count[f['severity']]}"
    return found


def verdict(found: list[dict]) -> str:
    n = sum(is_blocker(f) for f in found)
    return f"🛑 Not ready to merge: {n} blocker{'s' * (n > 1)}" if n else "✅ Ready to merge"


def locations(f: dict, indent: str = "  ") -> list[str]:
    """One bullet for each location of the description."""
    return [f"{indent}- `{d['where']}` - {d['note'].strip()}" for d in f["description"]]


def render_report(store: Store, state: dict, found: list[dict]) -> str:
    """The report template. The file has all that the user can read: the chat gets only the verdict and a link."""
    n = state["review"]["round"]
    head = f"## Report: {store.name}" + (f" (check of the fixes of review-{n - 1}.md)" if n > 1 else "")
    if n > 1 and state["review"].get("kind") != "check":
        head = f"## Report: {store.name} (review {n})"
    out = [head, "", f"## {verdict(found)}", ""]
    for title, part in (("Blockers", True), ("Later", False)):
        rows = [f for f in found if is_blocker(f) == part]
        out += [f"**{title}:**", ""] * bool(rows)
        for f in rows:
            mark, word = SEVERITY[f["severity"]]
            out.append(f"- {mark} [{f['id']}] [{word}] {f['title']}" + (" · New" if n > 1 and f.get("new") else ""))
        out += [""] * bool(rows)
    out.pop()
    for f in found:
        mark, word = SEVERITY[f["severity"]]
        out += [
            "",
            f"### {mark} [{f['id']}] [{word}] {f['title']}",
            "- **Description:**",
            *locations(f),
            f"- **Impact:** {f['impact']}",
        ]
        if f.get("blocker"):
            out.append(f"- **Blocks the merge:** {f['blocker']}")
        if f.get("same_as"):
            out.append(f"- **Same kind as:** {f['same_as']}")
        for x in f.get("also", []):  # the same bug, found by the other axis
            out += [
                f"- **Also found by the {x['axis'].capitalize()} axis ({x['severity']}):** {x['title']}",
                *locations(x),
            ]
        fix = str(f["fix"]).strip()
        out += ["- **Recommended Fix:**"] + (
            [fix] if fix.startswith("```") else ["```bash" if is_command(fix) else "```diff", fix, "```"]
        )
        out += [
            f"- **Proof:** level {f['level']} ({LEVELS[int(f['level'])]}): {f.get('ran', '')}",
            "```",
            str(f["proof"]).strip(),
            "```",
        ]
        if f.get("decision"):
            out.append(f"- **Decision:** {f['decision']}")
    return "\n".join(out + review_notes(store, state)) + "\n"


def review_notes(store: Store, state: dict) -> list[str]:
    """What each axis proved and cleared, the run of the app, and what differs from the plan."""
    out = ["", "## Notes"]
    for axis in review_axes(state):
        r = axis_report(store, state["review"]["round"], axis)
        safe = r["safe_because"]
        level = int(safe.get("level") or 0)
        proof = f"level {level}, {LEVELS[level]}" if level in LEVELS else "unproven"
        out += ["", f"### {axis.capitalize()} axis", "", f"- What it does: {r.get('does', '')}"]
        out.append(f"- Safe because: {safe['fact']} ({proof})")
        if safe.get("proof"):
            out += ["```", str(safe["proof"]).strip(), "```"]
        out += [f"- Cleared: {c}" for c in r.get("cleared", [])]
        if r.get("before_merge"):
            out.append(f"- Before you merge: {r['before_merge']}")
    app = []
    for path in app_reports(state):
        for c in json.loads((store.root / path).read_text(encoding="utf-8"))["cases"]:
            files = " ".join(f"`{Path(path).parent / e}`" for e in c["evidence"])
            app.append(f"- {c['id']} {c['result']}: {c['saw']}. Evidence: {files}")
    if app:
        out += ["", "### Running app", "", *app, "", "The finish deletes the evidence."]
    if skip := state.get("app_skipped"):
        out += ["", "### Running app", "", f'Not verified in the app. The user said: "{skip["quote"]}".']
    if "not_reproduced" in (found := state.get("diagnosis") or {}):
        out += ["", "### The bug", "", f"Not reproduced. {not_reproduced(found)}."]
    plan = [f"- Task {d['task']} changed `{d['file']}`: {d['reason']}" for d in state["deviations"]]
    plan += [f"- Task {t}: `{f}` changed after its red result" for t, f in changed_tests(state)]
    if plan:
        out += ["", "### Differences from the plan", "", *plan]
    return out


def write_report(store: Store, state: dict) -> None:
    path = review_path(store, state["review"]["round"])
    path.parent.mkdir(exist_ok=True)
    path.write_text(render_report(store, state, state["review"]["findings"]), encoding="utf-8")


def owner_task(store: Store, state: dict, f: dict, given: str | None) -> str:
    """The task that gets the fix. A finding in the final task goes to the task that declares its file."""
    task = given or f["task"]
    if task in state["tasks"] and state["tasks"][task]["kind"] not in AT_END or given:
        if task not in state["tasks"]:
            raise Stop(f"there is no task {task}.", 2)
        return task
    file = f["where"].split(":")[0]
    owner = next(
        (
            t.id
            for t in store.spec().tasks
            if file in t.files and state["tasks"].get(t.id, {}).get("kind") not in AT_END
        ),
        None,
    )
    if not owner:
        raise Stop(f"{f['id']}: no task declares {file}. Name the task: --fix {f['id']}=<task>", 2)
    return owner


def add_fix_steps(store: Store, fixes: list[tuple[dict, str]], n: int) -> None:
    """Write each fix as an open step of its task."""
    p = store.artifact("tasks")
    lines = p.read_text(encoding="utf-8").splitlines()
    for f, task in fixes:
        steps = [i for i, line in enumerate(lines) if re.match(rf"\s*- \[.\]\*?\s*{re.escape(task)}\.\d+", line)]
        if not steps:
            raise Stop(f"task {task} has no step in tasks.md.", 2)
        last = max(int(re.findall(rf"{re.escape(task)}\.(\d+)", lines[i])[0]) for i in steps)
        lines.insert(steps[-1] + 1, f"- [ ] {task}.{last + 1} Fix [R{n} {f['id']}] {f['title']}")
    old = p.read_text(encoding="utf-8")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    errors = spec_lint.lint(store.dir, "tasks")
    if errors:  # the decisions must not break the plan
        p.write_text(old, encoding="utf-8")
        raise Stop("tasks.md would have lint errors. Nothing changed.\n" + "\n".join(str(f) for f in errors[:10]))


def approve_tasks_file(store: Store, state: dict, quote: str) -> None:
    """The decisions of the user approve the new version of tasks.md."""
    state["artifacts"]["tasks"].update(sha256=store.digest("tasks"), approved={"at": stamp(now()), "quote": quote})
    old = store.work / "approved"
    old.mkdir(exist_ok=True)
    (old / "tasks.md").write_text(store.artifact("tasks").read_text(encoding="utf-8"), encoding="utf-8")


def general_rule(f: dict) -> list[str]:
    if not f.get("rule"):
        return []
    return [
        f"  The rule of the user: {f['rule']}",
        "  Make the code obey this rule for each case, not only for the case below.",
    ]


def apply_fixes(store: Store, state: dict, fixes: list[tuple[dict, str]], quote: str) -> list[str]:
    """Record the fixes in tasks.md, approve that version, and open each task that has a fix."""
    n = state["review"]["round"]
    add_fix_steps(store, fixes, n)
    approve_tasks_file(store, state, quote)
    load_tasks(store, state)
    notes: dict[str, list[str]] = {}
    files = {t.id: t.files for t in store.spec().tasks}
    for f, task in fixes:
        notes.setdefault(task, []).append(
            "\n".join(
                [f"- [{f['id']}] {f['where']}: {f['title']}", *locations(f), *general_rule(f), "  Fix:", str(f["fix"])]
            )
        )
        declared = set(files.get(task, [])) | {d["file"] for d in state["deviations"] if d["task"] == task}
        extra = [
            p
            for p in dict.fromkeys(
                re.findall(r"^(?:(?:\+\+\+ b|--- a)/|// (?=[^:\n]+:\d))([^:\t\n]+)", str(f["fix"]), re.MULTILINE)
            )
            if p not in declared
        ]
        for p in extra:  # the user decided the fix, so its files belong to the task
            state["deviations"].append({"task": task, "file": p, "reason": f"review {n} {f['id']}: the fix changes it"})
        if extra:
            notes[task].append(f"  You may also change: {', '.join(extra)}.")
    for task, items in notes.items():
        reopen(store, state, task, "\n".join([f"Review {n}. The user said: {quote}", *items]))
    state["phase"], state["status"], state["wave"] = "execute", "running", None
    state["rework_mode"] = "single"  # one implementer fixes the findings
    show_marks(store, state)
    return list(notes)


def review_say(store: Store, state: dict, found: list[dict], more: str) -> str:
    """The message for the chat: the verdict, the number of findings, and a link to the report."""
    counts = " · ".join(f"{sev} {k}" for sev in SEVERITY if (k := sum(f["severity"] == sev for f in found)))
    path = review_path(store, state["review"]["round"])
    return f"SAY **{verdict(found).split(' ', 1)[1]}.** Findings: {counts or 'none'}. {more}Report: {link(store, path)}"


def review_gate(store: Store, state: dict) -> None:
    need_no_drift(store, state)
    rv = review_round(state)
    n = rv["round"]
    path = review_path(store, n)
    if state["status"] == "awaiting_approval":
        if rv["stage"] in ("fixed", "decided"):
            print(f"GATE review {n} {rv['stage'].upper()}. REPORT {link(store, path)}\n{finish_or_review(store)}")
            return
    elif rv["stage"] != "briefed":
        raise Stop(f"no review runs. Run: spec.py next {store.name}", 2)
    reports, bad = {}, []
    for axis in review_axes(state):  # the errors of both axes in one stop, so that both reviewers correct their files
        try:
            reports[axis] = axis_report(store, n, axis)
        except Stop as e:
            bad.append(str(e))
    if bad:
        raise Stop("\n".join(bad))
    found = numbered(reports)
    blockers = [f for f in found if is_blocker(f)]
    proven = [f for f in blockers if int(f["level"]) >= 4 and not f.get("same_as")]
    rv["findings"] = found
    if state["status"] != "awaiting_approval" and proven and state["reviews"] < AUTO_REWORK:
        state["reviews"] += 1
        pairs = [(f, owner_task(store, state, f, None)) for f in proven]
        for f in found:
            if f in proven:
                f["decision"] = "fix (automatic: proven at level 4 or 5)"
            else:
                f["decision"] = f"open: review {n + 1} checks it again" if is_blocker(f) else LATER
        apply_fixes(store, state, pairs, "automatic rework of the proven blockers")
        rv.update(stage="auto", next="check")
        write_report(store, state)
        remember(state)
        more = f"I fix the proven blockers now. Then a short check of the fixes writes a second report, review-{n + 1}.md. "
        print(f"REWORK automatic, {AUTO_REWORK} round at most: {', '.join(f['id'] + ' task ' + t for f, t in pairs)}")
        print(f"{review_say(store, state, found, more)}\nNEXT execute. Run: spec.py wave {store.name}")
        return
    rv["stage"] = "shown"
    write_report(store, state)
    open_gate(store, state, review=store.rel(path), findings=len(found))
    done = sum(t["status"] == "done" for t in state["tasks"].values())
    final = next((v for v in reversed(state["tasks"].values()) if v["kind"] == "final"), {})
    code = final.get("green", {}).get("exit")
    print(f"GATE review {store.rel(path)}\nBASE {state['base_commit'] or 'none'}")
    print(f"TASKS {done}/{len(state['tasks'])} FULL SUITE exit={code} LOG {final.get('log')}")
    later = len(found) - len(blockers)
    more = f"{later} go{'es' * (later == 1)} to later work. " if later else ""
    more += "The full suite passes. " if code == 0 else f"The full suite has exit code {code}. "
    more += app_note(state)
    more += "The bug was not reproduced. " * ("not_reproduced" in (state.get("diagnosis") or {}))
    print(review_say(store, state, found, more))
    for f in found:
        print(
            f"{'BLOCKER' if is_blocker(f) else 'LATER'} {f['id']} {f['title']}"
            + (f" ({f['blocker']})" if is_blocker(f) else "")
        )
    same = [f for f in blockers if f.get("same_as")]
    for f in same:
        print(
            f"SAME KIND {f['id']} as {f['same_as']}. A second patch of this kind is not permitted. Ask the user: "
            f'a general safe rule, a change of the design, or later. Then: --rule "{f["id"]}=<the rule or the change>" or --later {f["id"]}'
        )
    if blockers:
        print(
            "Ask the user for a decision on each BLOCKER: fix, won't fix (with a reason) or later. Do not ask about a LATER line.\n"
            f'Then: spec.py decide {store.name} --fix ID [--fix ID=TASK] --rule "ID=rule" --wontfix "ID=reason" --later ID --quote "<exact words>"'
        )
        if rv.get("kind") != "check":
            print(f"Say in the question: after a fix, a short check writes a second report, review-{n + 1}.md.")
    else:
        print(finish_or_review(store))
        if found:
            print(
                f'The user can name a finding to fix now: spec.py decide {store.name} --fix ID --quote "<exact words>"'
            )
    print(go_on(store.name))


def cmd_decide(store: Store, a) -> None:
    """Record the decision of the user for each blocker, and for a finding that the user wants to fix now. The other
    findings go to later work. A fix opens its task."""
    a.quote = words(a.quote)
    with store.edit() as state:
        rv = review_round(state)
        if state["phase"] != "review" or state["status"] != "awaiting_approval" or rv.get("stage") != "shown":
            raise Stop(f"no review report waits for a decision. Run: spec.py gate {store.name}", 2)
        need_no_drift(store, state)  # the decision approves tasks.md
        found = {f["id"]: f for f in rv["findings"]}
        fix = dict(x.split("=", 1) if "=" in x else (x, None) for x in a.fix)
        rule = dict(x.split("=", 1) if "=" in x else (x, "") for x in a.rule)
        wont = dict(x.split("=", 1) if "=" in x else (x, "") for x in a.wontfix)
        named = list(fix) + list(rule) + list(wont) + a.later
        unknown = [i for i in named if i not in found]
        twice = sorted({i for i in named if named.count(i) > 1})
        missing = [i for i, f in found.items() if i not in named and is_blocker(f)]
        no_reason = [i for i, r in [*wont.items(), *rule.items()] if not r.strip()]
        patch = [i for i in fix if found.get(i, {}).get("same_as")]
        if unknown or twice or missing or no_reason or patch:
            raise Stop(
                "; ".join(
                    text
                    for ids, text in (
                        (unknown, f"no finding {', '.join(unknown)}"),
                        (twice, f"more than one decision for {', '.join(twice)}"),
                        (missing, f"no decision for {', '.join(missing)}"),
                        (no_reason, f"--wontfix needs ID=reason, and --rule needs ID=rule, for {', '.join(no_reason)}"),
                        (
                            patch,
                            f"{', '.join(patch)} has the kind of an earlier finding: use --rule ID=rule or --later",
                        ),
                    )
                    if ids
                ),
                2,
            )
        pairs = [
            (found[i], owner_task(store, state, found[i], t)) for i, t in [*fix.items(), *((i, None) for i in rule)]
        ]
        later = [f for i, f in found.items() if i not in fix and i not in rule and i not in wont]
        for f, task in pairs:
            f["decision"] = f"fix, in task {task}"
        for i, text in rule.items():
            found[i]["decision"] += f", with a general rule: {text.strip()}"
            found[i]["rule"] = text.strip()
        for i, reason in wont.items():
            found[i]["decision"] = f"won't fix: {reason.strip()}"
        for f in later:
            f["decision"] = "fix later: the user said so" if f["id"] in a.later else LATER
        rv["decided"] = {"at": stamp(now()), "quote": a.quote}
        if pairs:
            tasks = apply_fixes(store, state, pairs, a.quote)
        write_report(store, state)  # after tasks.md, so that a refused decision writes no file
        remember(state)
        # one check follows the fix of a blocker. After that check, the user decides if another review runs
        check = rv.get("kind") != "check" and any(is_blocker(f) for f, _ in pairs)
        rv["stage"] = "auto" if check else "fixing" if pairs else "decided"
        if check:
            rv["next"] = "check"
        path = review_path(store, rv["round"])
        record(store, state, "decided", review=store.rel(path))
        n = rv["round"]
    print(f"DECIDED fix={len(pairs)} wontfix={len(wont)} later={len(later)} REPORT {link(store, path)}")
    if pairs:
        after = (
            f"SAY A short check of the fixes follows. It writes a second report, review-{n + 1}.md.\n" if check else ""
        )
        print(
            f"REWORK task {', '.join(tasks)}. One implementer fixes them.\n{after}"
            f"If a fix changes a requirement or the design, read {PHASE_DIR / 'sync.md'} first.\nNEXT execute. Run: spec.py wave {store.name}"
        )
    else:
        print(f"No fix.\n{finish_or_review(store)}")


def cmd_review(store: Store, a) -> None:
    """Start the next review round, after the fixes or after the decisions."""
    with store.edit() as state:
        rv = review_round(state)
        if (
            state["phase"] != "review"
            or state["status"] != "awaiting_approval"
            or (rv["stage"] == "shown" and any(is_blocker(f) and not f.get("decision") for f in rv["findings"]))
        ):
            raise Stop(f"a review starts only after the decisions or the fixes. Run: spec.py gate {store.name}", 2)
        need_no_drift(store, state)
        review_scope(store, state)  # it can refuse, so it runs before a file changes
        need_decisions(store, state, "another review")
        state["status"] = "running"
        rv.update(stage="done", next="full", asked=True)
        print_review_briefs(store, state)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Own the state of each spec in .specs/<name>/.")
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, fn, *args, named=True):
        c = sub.add_parser(name, help=(fn.__doc__ or "").split("\n")[0])
        if named:
            c.add_argument("name")
        for flags, kw in args:
            c.add_argument(*flags, **kw)
        c.set_defaults(fn=fn)

    task = (["task"], {})
    add_tool = (
        ["--add"],
        {
            "action": "append",
            "default": [],
            "metavar": "'[LANGUAGE] KIND=TOOL'",
            "help": "a lint, format or types tool",
        },
    )
    add(
        "new",
        cmd_new,
        (["--workflow"], {"required": True, "choices": list(FLOWS)}),
        (["--request"], {"required": True, "help": "the exact request of the user"}),
        (["--new-project"], {"action": "store_true", "help": "the repository has no source code yet"}),
        (["--system"], {"metavar": "PATH", "help": "the system design that this spec builds a part of"}),
    )
    add("next", cmd_next, (["--run"], {}), (["--take"], {"action": "store_true"}))
    s = sub.add_parser("status")
    s.add_argument("name", nargs="?")
    s.set_defaults(fn=cmd_status)
    add(
        "set",
        cmd_set,
        (["key"], {"choices": ["test_command", "start_command", "time_limit", "base_commit"]}),
        (["value"], {}),
    )
    add("log", cmd_log, (["text"], {"help": 'the question and the exact answer, or "-" for standard input'}))
    add(
        "agree",
        cmd_agree,
        (["text"], {"help": 'the fields that you and the user agree on, or "-" for standard input'}),
        (["--quote"], {"help": "the exact words of the user"}),
    )
    add("park", cmd_park, (["text"], {"help": 'a technical wish for the design, or "-" for standard input'}))
    add(
        "explore",
        cmd_explore,
        (["focus"], {"nargs": "+", "help": f'{", ".join(FOCUS)}. Add a question after a colon: "domain: <question>"'}),
    )
    add("analyze", cmd_analyze, (["--job"], {"choices": ["requirements", "approaches"]}))
    add(
        "approach",
        cmd_approach,
        (["text"], {"nargs": "?", "help": 'the approaches and the exact answer, or "-" for standard input'}),
        (["--none"], {"metavar": "REASON", "help": "only one real approach exists, and it adds no library or server"}),
        add_tool,
    )
    add(
        "offer",
        cmd_offer,
        (
            ["text"],
            {"nargs": "?", "help": 'what you offered and the exact answer, or "-". With no text: the open offers'},
        ),
        (["--yes"], {"action": "append", "default": [], "choices": list(GIVES)}),
        (["--no"], {"action": "append", "default": [], "metavar": "OFFER"}),
        add_tool,
    )
    add(
        "project",
        cmd_project,
        (["text"], {"help": 'the design approaches, the exact answers and the tree, or "-"'}),
        (["--design"], {"action": "append", "default": [], "metavar": "'APP=DESIGN APPROACH'"}),
        (["--move"], {"choices": MOVES, "help": "in a repository with code: how far the change goes"}),
        (["--standards"], {"choices": ["yes", "no"]}),
        (["--verify"], {"metavar": "FOLDER|no", "help": "the folder of the verify-<app> skill that the user wants"}),
        (["--tool"], {"help": "the tool that drives the app"}),
    )
    add(
        "restructure",
        cmd_restructure,
        (["text"], {"help": 'the words of the user that ask for another structure, or "-" for standard input'}),
    )
    add("asked", cmd_asked, (["words"], {"nargs": "+", "help": "the words of the request that ask for options"}))
    add("research", cmd_research, (["need"], {"nargs": "+", "help": "a need that no table of the stack answers"}))
    add("gate", cmd_gate)
    add("decisions", cmd_decisions)
    add(
        "diagnosed",
        cmd_diagnosed,
        (
            ["--allow"],
            {
                "action": "append",
                "default": [],
                "metavar": "FILE",
                "help": "a file that the user changed in this phase",
            },
        ),
        (["--not-reproduced"], {"metavar": "QUOTE", "help": "the words of the user that continue with only a log"}),
    )
    add("approve", cmd_approve, (["--quote"], {"required": True}))
    add("mode", cmd_mode, (["mode"], {"choices": list(MODES)}), (["--quote"], {"required": True}))
    add(
        "optional",
        cmd_optional,
        (["choice"], {"help": "at the gate of the tasks: property, e2e, both or none"}),
        (["--quote"], {"required": True}),
    )
    add("skip-app", cmd_skip_app, (["--quote"], {"required": True}))
    add(
        "reject",
        cmd_reject,
        (["--note"], {"required": True}),
        (
            ["--task"],
            {"action": "append", "help": "at the review gate: a task to open again, for a change that no finding has"},
        ),
    )
    add(
        "decide",
        cmd_decide,
        (["--fix"], {"action": "append", "default": [], "metavar": "ID[=TASK]"}),
        (["--rule"], {"action": "append", "default": [], "metavar": "ID=RULE", "help": "a fix with a general rule"}),
        (["--wontfix"], {"action": "append", "default": [], "metavar": "ID=REASON"}),
        (["--later"], {"action": "append", "default": [], "metavar": "ID"}),
        (["--quote"], {"required": True}),
    )
    add("review", cmd_review)
    add("sync", cmd_sync, (["--take"], {"action": "store_true"}))
    add("wave", cmd_wave)
    add("extract", cmd_extract, task)
    add("red", cmd_red, task)
    add("green", cmd_green, task)
    add("verified", cmd_verified, task)
    add("wave-check", cmd_wave_check)
    add("allow", cmd_allow, task, (["file"], {}), (["reason"], {}))
    add("unblock", cmd_unblock, task, (["--note"], {}))
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    try:
        store = Store(repo_root(), a.name) if getattr(a, "name", None) else None
        if store and a.command == "sync" and not store.path.is_file():
            rebuild_state(store)
        if store and a.command not in ("new", "decisions"):  # decisions also reads a done spec
            store.load()
        a.fn(store, a)
        return 0
    except Stop as e:
        print(e)
        return e.code


if __name__ == "__main__":
    with contextlib.suppress(AttributeError, ValueError):  # "| head" must not cause a traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())

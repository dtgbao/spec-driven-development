#!/usr/bin/env python3
"""Grade the eval runs of one iteration.

Usage: python3 -B evals/grade.py <iteration-dir>

Writes grading.json into each <eval>/<harness>/run-*/ folder. Each eval in cases/<skill>.json lists its expectations.
CHECKS below holds one check for each expectation, in the same order. A check reads only the outputs/ folder,
so it grades a committed run and a new run in the same way.
"""
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import cases

EV = Path(__file__).resolve().parent
SPEC_LINT = EV.parent / "skills/spec-flow/scripts/spec_lint.py"
STEERING = EV.parent / "skills/spec-steering/scripts/steering.py"
LENDING = EV / "fixtures/lending"
SHOP = EV / "fixtures/shop"
URL = re.compile(r"https://[^\s<>`|)\]]+")
NOT_DOCS = re.compile(r"stackoverflow|stackexchange|medium\.com|dev\.to|reddit|skills\.sh|surge\.sh|github\.com/[^/]+/[^/]*skills")
WRITES = ("Write", "Edit", "MultiEdit", "NotebookEdit")
DECISIONS = (r"HTTP-?only", r"Out of stock", r"NUMERIC\(10,\s*2\)")
TASK = re.compile(r"^- \[(.)\] (\d+)\.(\d+)(\*?) ", re.MULTILINE)


class Run:
    """The outputs of one run. Claude Code runs have turns/*.jsonl. The other harnesses have one raw session."""

    def __init__(self, run_dir: Path):
        self.dir, self.out = run_dir, run_dir / "outputs"
        self.raw = "\n".join(p.read_text(errors="replace") for p in sorted(self.out.glob("*.json*")) if p.is_file())
        s = self.out / "summary.json"
        self.summary = json.loads(s.read_text()) if s.exists() else {}
        d = self.out / "change.diff"
        self.diff = d.read_text() if d.exists() else ""
        specs = sorted(p for p in (self.out / "specs").glob("*") if p.is_dir()) if (self.out / "specs").is_dir() else []
        self.spec = specs[0] if specs else None
        self.standard = self.out / "coding-standards"
        msgs = {}  # each main-agent message: a list of (tool name, input). The stream gives one event for each block
        for log in sorted((self.out / "turns").glob("*.jsonl")):
            for line in log.read_text().splitlines():
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
                    msgs.setdefault(e["message"].get("id") or len(msgs), []).extend(
                        (b["name"], b.get("input", {})) for b in e["message"]["content"] if b.get("type") == "tool_use")
        self.messages = list(msgs.values())

    def art(self, name: str) -> str:
        p = self.spec / name if self.spec else None
        return p.read_text() if p and p.is_file() else ""

    def state(self) -> dict:
        for p in (self.spec / ".flow/state.json", self.spec / "state.json") if self.spec else ():
            if p.is_file():
                return json.loads(p.read_text())
        return {}

    def agents(self, kind: str) -> list[int]:
        """The number of subagents of this kind that each main-agent message started."""
        return [sum(1 for n, i in m if n in ("Agent", "Task") and (i.get("subagent_type") or "").split(":")[-1] == kind) for m in self.messages]

    def reviews(self) -> list[Path]:
        if not self.spec:
            return []
        found = list(self.spec.glob("review-*.md")) + list(self.spec.glob("reviews/review-*.md"))
        return sorted(found, key=lambda p: int(re.findall(r"\d+", p.stem)[0]))

    def final(self) -> str:
        """The last message of the main agent in a raw session of another harness."""
        texts = []
        for p in self.out.glob("session.json"):  # devin
            texts += [s.get("message") or "" for s in json.loads(p.read_text()).get("steps", []) if s.get("source") == "agent"]
        texts += re.findall(r'"type": "agent_message", "text": "((?:[^"\\]|\\.)*)"', self.raw)  # codex
        texts += re.findall(r'"type":"assistant.message","data":\{"messageId":"[^"]*","content":"((?:[^"\\]|\\.)*)"', self.raw)  # copilot
        texts = [t for t in texts if t.strip()]
        return texts[-1] if texts else ""


def R(ok, evidence) -> tuple[bool, str]:
    return bool(ok), str(evidence)


def lint(script: Path, *args: str) -> tuple[bool, str]:
    r = subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True, check=False)
    m = re.search(r"errors=(\d+) warnings=(\d+)", r.stdout + r.stderr)
    if not m:
        return False, (r.stdout + r.stderr).strip()[-300:]
    first = [l for l in r.stdout.splitlines() if " error " in l][:2]
    return m.group(1) == "0", f"{m.group(0)} {'; '.join(first)}"[:400]


def spec_lint(r: Run):
    return lint(SPEC_LINT, str(r.spec)) if r.spec else (False, "no spec")


def steering_lint(root: Path | None = None):
    def check(r: Run):
        if not (r.standard / "SKILL.md").is_file():
            return False, "no coding-standards/SKILL.md"
        return lint(STEERING, "lint", str(r.standard), *(["--root", str(root)] if root else []))
    return check


def tasks(r: Run) -> list[tuple[str, int, bool]]:
    """(mark, task number, optional) for each step of tasks.md."""
    return [(m.group(1), int(m.group(2)), bool(m.group(4))) for m in TASK.finditer(r.art("tasks.md"))]


def required_checked(r: Run):
    steps = tasks(r)
    last = max((n for _, n, _ in steps), default=0)
    open_ = [f"{n}" for mark, n, opt in steps if not opt and n != last and mark != "x"]
    return R(steps and not open_, f"{len(steps)} steps, last task {last}, open required: {sorted(set(open_))[:10]}")


def no_optional_checked(r: Run):
    opt = [(mark, n) for mark, n, o in tasks(r) if o]
    return R(not [x for x in opt if x[0] == "x"], f"{len(opt)} optional steps: {opt[:8]}")


def state_is(**want):
    def check(r: Run):
        st = r.state() or r.summary
        got = {k: st.get(k) for k in want}
        return R(got == want, got)
    return check


def peak_under(limit: int):
    return lambda r: R(0 < r.summary.get("peak_context", 0) < limit, f"peak {r.summary.get('peak_context')}")


def suite_green(r: Run):
    s = r.summary.get("full_suite", {})
    return R(s.get("exit") == 0, s)


def done(r: Run):
    return R(r.summary.get("status") == "done" and r.summary.get("phase") == "done", {k: r.summary.get(k) for k in ("phase", "status")})


def no_denials(r: Run):
    d = [t["denied"] for t in r.summary.get("turns", [])]
    return R(d and not any(d), f"denied per turn: {d}")


def references(n: int):
    def check(r: Run):
        refs = sorted(p.relative_to(r.standard).as_posix() for p in (r.standard / "references").rglob("*.md"))
        return R((r.standard / "SKILL.md").is_file() and len(refs) >= n, refs)
    return check


def standard_text(r: Run) -> str:
    return "\n".join(p.read_text(errors="replace") for p in sorted(r.standard.rglob("*.md"))) if r.standard.is_dir() else ""


def when_to_apply(n: int):
    """The "## When to Apply" section of SKILL.md has n task bullets or more."""
    def check(r: Run):
        p = r.standard / "SKILL.md"
        m = re.search(r"^## When to Apply\n(.*?)(?=^## |\Z)", p.read_text(errors="replace") if p.is_file() else "", re.DOTALL | re.MULTILINE)
        tasks = re.findall(r"^- \S.*", m.group(1), re.MULTILINE) if m else []
        return R(len(tasks) >= n, f"{len(tasks)} tasks" if m else "no When to Apply section")
    return check


def names(*patterns: str):
    """The coding standard or the replies name each pattern, for example a major version of the stack."""
    def check(r: Run):
        t = r.out / "transcript.md"
        text = standard_text(r) + "\n" + (t.read_text(errors="replace") if t.is_file() else "")
        missing = [p for p in patterns if not re.search(p, text, re.IGNORECASE)]
        return R(text and not missing, f"missing: {missing}" if missing else "all named")
    return check


def docs_pages(r: Run) -> dict[str, set[str]]:
    """The official docs pages of each reference file: its "## Reference" items, or its old Evidence lines."""
    out: dict[str, set[str]] = {}
    for p in sorted((r.standard / "references").rglob("*.md")) if r.standard.is_dir() else []:
        text = p.read_text(errors="replace")
        ref = re.search(r"^## Reference\n(.*)", text, re.DOTALL | re.MULTILINE)
        lines = [l for l in (ref.group(1) if ref else "").splitlines() if l.startswith("- ")]
        lines += [l for l in text.splitlines() if l.startswith("**Evidence:**")]
        out[p.relative_to(r.standard).as_posix()] = {u.rstrip(".,;:") for l in lines for u in URL.findall(l) if not NOT_DOCS.search(u)}
    return out


def docs_evidence(n: int):
    def check(r: Run):
        pages = set().union(*docs_pages(r).values()) if docs_pages(r) else set()
        return R(len(pages) >= n, f"{len(pages)} official docs pages in the references")
    return check


def bash_commands(r: Run) -> list[str]:
    return [i.get("command", "") for m in r.messages for name, i in m if name == "Bash"]


def ran_standards_search(r: Run):
    found = [c for c in bash_commands(r) if "steering" in c and re.search(r"\bskills\b[^;|&\n]*--standards\b", c)]  # also "$S skills $f --standards"
    return R(found, found[:3])


def replies(r: Run) -> str:
    """The replies of the main agent in transcript.md, with no user turn."""
    t = r.out / "transcript.md"
    return re.sub(r"(?m)^\*\*User:\*\*.*$", "", t.read_text(errors="replace")) if t.is_file() else ""


ITEM_CODE = re.compile(r"\bGUESS\b|^\s*\**[cnq]\d+[.:)]|\b(?:CONFLICT|BREAK|CANDIDATE|NEW)\b", re.MULTILINE)


def plain_questions(r: Run):
    """Since 2026-12-17 a question has a title of words and full-answer options, with no item code or label."""
    text = replies(r)
    found = [m.group(0).strip() for m in ITEM_CODE.finditer(text)]
    return R(text and not found, f"found: {found[:5]}" if found else "no item code")


def asked_with_tool(r: Run):
    """The session used AskUserQuestion. A header has words, not a code such as C1. An option label is a full answer,
    not a number or a letter. In a single-choice question, the first option ends with "(Recommended)"."""
    qs = [q for m in r.messages for n, i in m if n == "AskUserQuestion" for q in i.get("questions") or []]
    bad = []
    for q in qs:
        head, labels = q.get("header", ""), [o.get("label", "") for o in q.get("options") or []]
        if not re.search(r"[A-Za-z]{3}", head) or ITEM_CODE.search(head):
            bad.append(f"header {head!r}")
        bad += [f"option {l!r}" for l in labels if not re.search(r"[A-Za-z]{2,}", l) or ITEM_CODE.search(l)]
        if not q.get("multiSelect") and labels and "(Recommended)" not in labels[0]:
            bad.append(f"first option of {head!r}: {labels[0]!r}")
    return R(qs and not bad, f"{len(qs)} questions, {[q.get('header') for q in qs][:8]}" + (f", bad: {bad[:5]}" if bad else ""))


def due_date_rule(r: Run):
    """The skill holds rules only, so the bug goes into the replies, not into the skill."""
    text = standard_text(r)
    bug = re.compile(r"\bbug\b|defect", re.IGNORECASE)
    ok = re.search(r"due date", text) and not bug.search(text) and bug.search(replies(r))
    return R(ok, f"due date: {bool(re.search(r'due date', text))}, bug in skill: {bool(bug.search(text))}, "
                 f"bug in replies: {bool(bug.search(replies(r)))}")


def no_outside_install(r: Run):
    installs = [c for c in bash_commands(r) if re.search(r"\bskills\s+(add|install)\b|npx\s+skills", c)]
    surge = re.findall(r"\S*surge\.sh\S*", standard_text(r))
    return R(not installs and not surge, f"installs: {installs[:2]}, surge.sh: {surge[:2]}")


def review_rounds(r: Run):
    rev, sub = r.reviews(), sum(r.agents("spec-reviewer"))
    return R(len(rev) >= 2 and sub >= 2 * len(rev), f"{[p.name for p in rev]}, {sub} spec-reviewer subagents")


def has_files(*names: str):
    return lambda r: R(r.spec and all((r.spec / f).is_file() for f in names), sorted(p.name for p in r.spec.iterdir()) if r.spec else "no spec")


spec_files = has_files("requirements.md", "design.md", "tasks.md")


def mode(kind: str):
    def check(r: Run):
        n = [x for x in r.agents("spec-implementer") if x]
        ok = {"parallel": max(n, default=0) >= 2, "serial": sum(n) >= 2 and max(n) == 1, "single": sum(n) == 1}[kind]
        return R(ok, f"spec-implementer starts per message: {n}")
    return check


def approved_of(*kinds: str):
    def check(r: Run):
        folder = next((p for p in (r.spec / ".flow/approved", r.spec / "approved") if p.is_dir()), None) if r.spec else None
        names = sorted(p.stem for p in folder.glob("*.md")) if folder else []
        return R(set(kinds) <= set(names), names)
    return check


approved = approved_of("intent", "requirements", "design")


def writes_outside_specs(r: Run):
    """No write of the main agent outside .specs/. A gate session can have no write: the subagents write the artifacts."""
    paths = [i.get("file_path") or i.get("notebook_path") or "" for m in r.messages for n, i in m if n in WRITES]
    out = [p for p in paths if "/.specs/" not in p and not p.startswith(".specs/")]
    return R(r.messages and not out, f"{len(paths)} writes, outside .specs/: {out[:5]}")


def decisions_found(r: Run):
    text = r.art("requirements.md") + r.art("design.md")
    return R(all(re.search(p, text, re.IGNORECASE) for p in DECISIONS), [p for p in DECISIONS if not re.search(p, text, re.IGNORECASE)] or "all found")


def no_reserved_tasks(r: Run):
    found = re.findall(r".{0,40}(?:discount|admin|waitlist).{0,40}", r.art("tasks.md"), re.IGNORECASE)
    return R(r.art("tasks.md") and not found, found[:3])


def all_required_checked(r: Run):
    open_ = sorted({n for mark, n, opt in tasks(r) if not opt and mark != "x"})
    return R(tasks(r) and not open_, f"{len(tasks(r))} steps, open required tasks: {open_[:10]}")


def no_implementer(r: Run):
    return R(not sum(r.agents("spec-implementer")), f"{sum(r.agents('spec-implementer'))} spec-implementer")


def started(kind: str):
    return lambda r: R(sum(r.agents(kind)), f"{sum(r.agents(kind))} {kind}")


def optional_names(word: str):
    def check(r: Run):
        lines = [l for l in r.art("tasks.md").splitlines() if (m := TASK.match(l)) and m.group(4)]
        return R(any(word.lower() in l.lower() for l in lines), lines[:5])
    return check


def finding_at_least(level: int):
    def check(r: Run):
        rev = r.reviews()
        ids = re.findall(r"\[P(\d)-\d+\]", rev[0].read_text()) if rev else []
        return R(any(int(i) <= level for i in ids), f"{rev[0].name if rev else 'no review'}: {sorted(set(ids))}")
    return check


def decided(r: Run):
    rev = r.reviews()
    text = rev[-1].read_text() if rev else ""
    heads = re.findall(r"(?m)^### .*\[P\d-\d+\]", text)
    decisions = re.findall(r"(?m)^- \*\*Decision:\*\*\s*\S", text)
    return R(rev and len(decisions) >= len(heads), f"{rev[-1].name if rev else 'no review'}: {len(heads)} findings, {len(decisions)} decisions")


def raw_has(*patterns: str):
    return lambda r: R(all(re.search(p, r.raw) for p in patterns), [p for p in patterns if not re.search(p, r.raw)] or "all found")


CHECKS = {
    "intake-explorer": [
        raw_has(r'"(agent_role|agentName|profile)"\s*:\s*"spec-explorer"'),
        raw_has(r"STATUS: done", r"exploration\.md"),
        lambda r: R(not re.search(r"\.specs/[\w-]+/(\.flow/)?interview\.md", r.raw), re.findall(r"\.specs/[\w-]+/(?:\.flow/)?interview\.md", r.raw)[:3]),
    ],
    "analyst-effort": [
        raw_has(r'"profile"\s*:\s*"spec-analyst"'),
        lambda r: R("src/lending/loans.py" in r.final(), r.final()[:300]),
    ],
    "shop-intake": [
        state_is(workflow="requirements-first", phase="intake", status="awaiting_approval"),
        started("spec-explorer"),
        writes_outside_specs,
        peak_under(100_000),
    ],
    "shop-requirements": [
        state_is(phase="requirements", status="awaiting_approval"),
        has_files("requirements.md"),
        spec_lint,
        approved_of("intent"),
        writes_outside_specs,
        peak_under(100_000),
    ],
    "shop-design": [
        state_is(phase="design", status="awaiting_approval"),
        has_files("requirements.md", "design.md"),
        spec_lint,
        approved_of("intent", "requirements"),
        decisions_found,
        writes_outside_specs,
        peak_under(100_000),
    ],
    "shop-tasks": [
        state_is(workflow="requirements-first", phase="tasks", status="awaiting_approval"),
        spec_files,
        spec_lint,
        approved,
        no_implementer,
        no_reserved_tasks,
        optional_names("Playwright"),
        writes_outside_specs,
        peak_under(100_000),
    ],
    "shop-workflow": [
        done,
        spec_files,
        spec_lint,
        decisions_found,
        no_reserved_tasks,
        all_required_checked,
        mode("single"),
        review_rounds,
        decided,
        suite_green,
        no_denials,
    ],
    **{f"shop-execute-{m}": [
        state_is(status="awaiting_choice"),
        required_checked,
        no_optional_checked,
        mode(m),
        lambda r: R((r.state().get("wave") or {}).get("checked") is True, r.state().get("wave", {}).get("id")),
        no_denials,
        peak_under(100_000),
    ] for m in ("parallel", "serial", "single")},
    "lending-steering-review": [
        references(6),
        steering_lint(LENDING),
        due_date_rule,
        spec_files,
        spec_lint,
        lambda r: R(re.search(r"(?m)^\+\s*def renew\b", r.diff), re.findall(r"(?m)^\+\s*def \w+", r.diff)[:5]),
        lambda r: R(r.diff and not re.search(r"(?m)^-.*max\(days_late, 1\)", r.diff), "no removed max(days_late, 1)" if r.diff else "no diff"),
        suite_green,
        review_rounds,
        done,
    ],
    "fresh-steering-sources": [
        steering_lint(),
        when_to_apply(3),
        names(r"next(\.?js)?\D{0,3}15", r"react\D{0,4}19"),
        docs_evidence(5),
        ran_standards_search,
        no_outside_install,
        plain_questions,
        asked_with_tool,
    ],
    "shop-steering-sources": [
        references(10),
        steering_lint(SHOP),
        when_to_apply(3),
        names(r"next(\.?js)?\D{0,3}15", r"react\D{0,4}19"),
        docs_evidence(5),
        ran_standards_search,
        no_outside_install,
        plain_questions,
        asked_with_tool,
    ],
    "shop-steering-review": [
        references(10),
        steering_lint(),
        spec_lint,
        finding_at_least(1),
        decided,
        review_rounds,
        suite_green,
        done,
    ],
}


def grade(run_dir: Path, ev: dict, harness: str) -> dict:
    r = Run(run_dir)
    checks = CHECKS[ev["name"]]
    assert len(checks) == len(ev["expectations"]), ev["name"]
    exps: list[dict[str, Any]] = []
    for text, fn in zip(ev["expectations"], checks):
        try:
            ok, evidence = fn(r)
        except Exception as e:  # noqa: BLE001 - a missing artifact fails its expectation, not the grader
            ok, evidence = False, f"check error: {e!r}"
        exps.append({"text": text, "passed": bool(ok), "evidence": str(evidence)[:500]})
    passed = sum(e["passed"] for e in exps)
    g = {"eval_id": ev["id"], "eval_name": ev["name"], "harness": harness, "expectations": exps,
         "summary": {"passed": passed, "failed": len(exps) - passed, "total": len(exps), "pass_rate": round(passed / len(exps), 3)}}
    (run_dir / "grading.json").write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
    return g


def main(iteration: str) -> int:
    evals = cases.load()
    for meta in sorted(Path(iteration).glob("eval-*/eval_metadata.json"), key=lambda p: int(p.parent.name.split("-")[1])):
        old = json.loads(meta.read_text())
        ev = evals.get(old["id"])
        if not ev or ev["name"] != old["name"]:
            print(f"{meta.parent.name:32} skip: eval {old['id']} {old['name']} is not in cases/")
            continue
        for run_dir in sorted(meta.parent.glob("*/run-*")):
            s = grade(run_dir, ev, run_dir.parent.name)
            print(f"{meta.parent.name:32} {run_dir.parent.name:12} {s['summary']['passed']}/{s['summary']['total']}")
            for e in s["expectations"]:
                if not e["passed"]:
                    print(f"    FAIL {e['text']}: {e['evidence'][:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

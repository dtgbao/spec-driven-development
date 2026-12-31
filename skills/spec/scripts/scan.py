#!/usr/bin/env python3
"""Write the briefs and the report of one security scan in .specs/scans/<date>-<scope>/. It has no state of a spec.

scan.py new SCOPE --plan -     writes one brief for each area of the plan
scan.py report NAME            checks each finding, runs its proof again, and writes report.md

The scan changes no file of the repository. This script compares the files before and after it.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec
from spec import Stop

SECURITY = spec.SKILL.parent / "security"
TOPICS = SECURITY / "references"
SCANNERS = {"feature": 3, "codebase": 8}  # the most areas of each kind of scope. Each area costs one subagent
SEVERITY = ("Critical", "High", "Medium", "Low", "Informational")
NOTE = SEVERITY[-1]  # a finding with no proof
APP_RESULTS = ("pass", "fail", "blocked")
PLAN = (
    '{"scope": "<words of the user>", "kind": "codebase|feature", "areas": [{"name": "login", "files": ["src/auth"], '
    '"entries": ["POST /login src/auth/routes.py:12, anyone"], "topics": ["authentication-mfa"]}], '
    '"test": "<command that runs one test>", "left_out": ["<area>: <reason>"]}'
)
FORM = (
    '{"area": "login", "findings": [{"severity": "High", "title": "…", "issue": "<class (CWE)>", "where": "file:line", '
    '"path": [{"where": "file:line", "note": "…"}], "misuse": "<the input, and what the person gets>", '
    '"proof": {"kind": "command", "command": "…", "shows": "…"} or {"kind": "app", "skill": "verify-<app>", "flow": "…", '
    '"expected": "…", "symptom": "…"} or {"kind": "none", "tried": "…"}, "remedy": "…", "fix": "<diff>", "residual": "…", '
    '"rules": ["<topic>"]}], "safe": ["…"], "not_checked": ["…"]}'
)


class Scan(spec.Store):
    """The folder of one scan, and its working files in .flow/."""

    def __init__(self, root: Path, name: str):
        super().__init__(root, name)
        self.dir = root / ".specs" / "scans" / name
        self.work = self.dir / spec.WORK
        self.path = self.work / "scan.json"
        self.proofs = self.dir / "proofs"

    def load(self) -> dict:
        if not self.path.is_file():
            raise Stop(f"there is no open scan {self.name} in {self.root / '.specs/scans'}.", 2)
        return json.loads(self.path.read_text(encoding="utf-8"))

    def out(self, area: str) -> Path:
        return self.work / "reports" / f"{area}.json"


# --- the plan


def words(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def texts(value: object) -> bool:
    return isinstance(value, list) and all(words(v) for v in value)


def plan_errors(root: Path, plan: dict) -> list[str]:
    limit, areas = SCANNERS[plan["kind"]], plan["areas"]
    names = [a["name"] for a in areas]
    found = []
    if not 1 <= len(areas) <= limit:
        found.append(f"a {plan['kind']} has 1 to {limit} areas. Name the others in left_out")
    if len(set(names)) < len(names):
        found.append("two areas have the same name")
    for a in areas:
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a["name"]):
            found.append(f'"{a["name"]}" is not a correct name. Use lowercase words with hyphens')
        found += [f"{a['name']}: {f} does not exist" for f in a["files"] if not (root / f).exists()]
        found += [f"{a['name']}: there is no topic {t}" for t in a["topics"] if not (TOPICS / f"{t}.md").is_file()]
        if not a["files"] or not a["topics"]:
            found.append(f"{a['name']}: an area has files and topics")
    return found


def read_plan(root: Path, text: str) -> dict:
    try:
        plan = json.loads(text)
        assert words(plan["scope"]) and plan["kind"] in SCANNERS and isinstance(plan["areas"], list)
        assert texts(plan.setdefault("left_out", [])) and isinstance(plan.setdefault("test", ""), str)
        for a in plan["areas"]:
            assert words(a["name"]) and texts(a["files"]) and texts(a["entries"]) and texts(a["topics"])
    except spec.BAD_REPORT:
        raise Stop(f"the plan must be {PLAN}", 2)
    if errors := plan_errors(root, plan):
        raise Stop("\n".join(["PLAN not accepted:", *(f"- {e}." for e in errors)]), 2)
    return plan


def head(root: Path) -> str:
    r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True, check=False)
    return r.stdout.strip() if r.returncode == 0 else "none"


def cmd_new(root: Path, a) -> None:
    if not (SECURITY / "SKILL.md").is_file():
        raise Stop(f"MISSING the skill security in {SECURITY}. It has the rules of the scan. Install it first.", 2)
    plan = read_plan(root, sys.stdin.read())
    base = name = f"{spec.now():%Y-%m-%d}-{a.scope}"
    n = 1
    while (scan := Scan(root, name)).dir.exists():
        n += 1
        name = f"{base}-{n}"
    for folder in (scan.proofs, scan.work / "reports"):
        folder.mkdir(parents=True)
    # The report tells how to attack an open weakness, so Git does not see it
    (scan.dir.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    state = {**plan, "commit": head(root), "files": spec.snapshot(scan)}
    scan.path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    apps = spec.find_verify_skills(scan)
    print(f"SCAN {name}")
    for area in plan["areas"]:
        lines = [f"SCAN {name} AREA {area['name']}", f"FILES {' '.join(area['files'])}"]
        lines += [f"ENTRY {e}" for e in area["entries"]]
        lines += [f"RULES {SECURITY / 'SKILL.md'}", *(f"RULES {TOPICS / t}.md" for t in area["topics"])]
        lines += [f"TEST {plan['test'] or 'none'}"]
        lines += [f"APP {s}" for s in apps] or ["APP none"]
        lines += [f"PROOFS {scan.rel(scan.proofs / area['name'])}", f"OUT {scan.rel(scan.out(area['name']))}"]
        (scan.proofs / area["name"]).mkdir()
        print(spec.write_lines(scan, area["name"], lines))


# --- the findings


def place_exists(root: Path, where: str) -> bool:
    if not re.fullmatch(spec.PLACE, where):
        return False
    file, _, lines = where.rpartition(":")
    path = root / file
    last = int(lines.split("-")[-1])
    return path.is_file() and 0 < last <= len(path.read_text(encoding="utf-8", errors="replace").splitlines())


def check_shape(f: dict) -> None:
    """Stop with an assertion if a finding does not have the fields of the form."""
    assert f["severity"] in SEVERITY
    assert all(words(f[k]) for k in ("title", "issue", "where", "misuse", "remedy", "residual"))
    assert isinstance(f["path"], list) and all(words(p["where"]) and words(p["note"]) for p in f["path"])
    assert texts(f["rules"]) and isinstance(f.setdefault("fix", ""), str)
    fields = {"command": ("command", "shows"), "app": ("skill", "flow", "expected", "symptom"), "none": ("tried",)}
    assert all(words(f["proof"][k]) for k in fields[f["proof"]["kind"]])


def finding_errors(scan: Scan, f: dict) -> list[str]:
    found = [
        f'"{w}" is not a line of the repository. Use <path>:<line> or <path>:<start>-<end>'
        for w in [f["where"], *(p["where"] for p in f["path"])]
        if not place_exists(scan.root, w)
    ]
    kind = f["proof"]["kind"]
    if kind == "none" and f["severity"] != NOTE:
        found.append(f"a finding with no proof is {NOTE}")
    if kind != "none" and not (
        spec.is_command(f["fix"]) or re.search(rf"^// {spec.PLACE}\s*$", f["fix"], re.MULTILINE)
    ):
        found.append("fix has no line // <path>:<start>-<end> above its hunk, and it is not a $ <command>")
    if kind == "app" and app_skill(scan, f) is None:
        found.append(f"the repository has no skill {f['proof']['skill']}. Use another proof, or kind none")
    return found


def app_skill(scan: Scan, f: dict) -> str | None:
    return next((s for s in spec.find_verify_skills(scan) if Path(s).parent.name == f["proof"]["skill"]), None)


def read_area(scan: Scan, area: str) -> tuple[dict, list[str]]:
    path = scan.out(area)
    if not path.is_file():
        return {}, [f"MISSING {scan.rel(path)}. Start spec-scanner with {scan.rel(scan.work / 'briefs' / area)}.md"]
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
        assert body["area"] == area and isinstance(body["findings"], list)
        assert texts(body["safe"]) and texts(body["not_checked"])
        for f in body["findings"]:
            check_shape(f)
    except spec.BAD_REPORT:
        return {}, [f"FORM {area}: {scan.rel(path)} must be {FORM}"]
    errors = [f'FORM {area}: "{f["title"]}": {e}.' for f in body["findings"] for e in finding_errors(scan, f)]
    commands: dict[str, str] = {}  # one command for two findings still fails after the fix of one of them
    for f in body["findings"]:
        if command := f["proof"].get("command"):
            if command in commands:
                errors.append(f'FORM {area}: "{f["title"]}": its proof has the command of "{commands[command]}".')
            commands.setdefault(command, f["title"])
    return body, errors


def run_proof(scan: Scan, f: dict) -> str:
    """Run the command of the proof again. Give the reason if it does not show the weakness."""
    proof = f["proof"]
    try:
        code, log = spec.run_command(scan, proof["command"], f"proof-{f['area']}")
    except Stop:
        return f"the command did not end in {spec.TIME_LIMIT} minutes"
    output = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[1:])
    if code in spec.NO_COMMAND:
        return f"the command did not run (exit {code})"
    if code == 0:
        return "the command passes. It must fail while the weakness is there"
    if proof["shows"] not in output:
        return f'the output does not have "{proof["shows"]}"'
    return ""


def app_result(scan: Scan, f: dict) -> tuple[str, str]:
    """The result of the run of the app and what it showed, or the line that starts the run."""
    folder = scan.proofs / f["area"] / f["key"]
    case = scan.work / "repro" / f"{f['key']}.md"
    path = folder / "report.json"
    proof = f["proof"]
    if not path.is_file():
        folder.mkdir(exist_ok=True)
        case.parent.mkdir(exist_ok=True)
        cells = [re.sub(r"\s*\n\s*", " ", proof[k]).replace("|", "\\|") for k in ("flow", "expected", "symptom")]
        table = ["| ID | Flow | Expected | Symptom |", "|---|---|---|---|", f"| R1 | {' | '.join(cells)} |"]
        case.write_text("\n".join(table) + "\n", encoding="utf-8")
        return "", f"REPRODUCE {scan.rel(case)} SKILL {app_skill(scan, f)} EVIDENCE {scan.rel(folder)}"
    try:
        one = json.loads(path.read_text(encoding="utf-8"))["cases"][0]
        assert one["result"] in APP_RESULTS and words(one["saw"]) and isinstance(one.get("evidence", []), list)
    except (*spec.BAD_REPORT, IndexError):
        return "blocked", f"{scan.rel(path)} does not have the form of spec-e2e"
    seen = [folder / Path(e).name for e in one.get("evidence", [])]
    if one["result"] == "fail" and not any(p.is_file() and p.stat().st_size for p in seen):
        return "blocked", "the run of the app left no evidence"
    return one["result"], one["saw"]


def no_proof(f: dict, reason: str) -> None:
    f.update(severity=NOTE, fix="", proof={"kind": "none", "tried": reason})


def merged(found: list[dict]) -> list[dict]:
    """Two areas can reach the same line. The more severe finding stays. Another weakness of that line also stays."""
    out: list[dict] = []
    for f in sorted(found, key=lambda f: (SEVERITY.index(f["severity"]), f["where"])):
        cwe = set(re.findall(r"CWE-\d+", f["issue"]))
        twin = next(
            (o for o in out if cwe & set(re.findall(r"CWE-\d+", o["issue"])) and spec.same_place(o, f)),
            None,
        )
        if twin:
            twin["rules"] = list(dict.fromkeys(twin["rules"] + f["rules"]))
        else:
            out.append(f)
    return out


# --- the report


def proof_text(scan: Scan, f: dict) -> str:
    proof = f["proof"]
    if proof["kind"] == "none":
        return f"None. {proof['tried']}"
    if proof["kind"] == "app":
        return f"{proof['saw']} Evidence: `{scan.rel(scan.proofs / f['area'] / f['key'])}`"
    return f'`{proof["command"]}` fails and shows "{proof["shows"]}"'


def render_finding(scan: Scan, f: dict) -> list[str]:
    where = "".join(f"\n  - `{p['where']}` {p['note']}" for p in f["path"])
    out = [
        f"**{f['id']}: {f['title']}**",
        f"- **Issue**: {f['issue']}. {f['misuse']}",
        f"- **Location**: `{f['where']}`{where}",
        f"- **Severity**: {f['severity']}",
        "- **Status**: Identified",
        f"- **Proof**: {proof_text(scan, f)}",
        f"- **Action**: No changes made. {f['remedy']}",
    ]
    if f["fix"] and f["proof"]["kind"] != "none":  # no proof, no diff
        out += ["- **Recommended fix** (not tested):", "", "```diff", f["fix"].strip("\n"), "```", ""]
    return [*out, f"- **Residual risk**: {f['residual']}", f"- Guided by: {', '.join(f['rules'])}", ""]


def bullets(items: list[str]) -> list[str]:
    return [f"- {i}" for i in items] or ["- None"]


def render(scan: Scan, state: dict, found: list[dict], bodies: list[dict], safe: list[str]) -> str:
    read = {t for a in state["areas"] for t in a["topics"]}
    unread = sorted(p.stem for p in TOPICS.glob("*.md") if p.stem not in read)
    out = [
        f"# Security scan: {state['scope']}",
        "",
        f"{spec.now():%Y-%m-%d}, commit `{state['commit']}`. {tally(found)}.",
        "",
        "This file tells how to attack open weaknesses. Do not put it in a public place.",
        "",
        "### Security Report",
        "",
    ]
    for f in found:
        out += render_finding(scan, f)
    if not found:
        out += ["Security Report: No security issues identified.", ""]
    out += ["### Checked", ""]
    out += [f"- **{a['name']}**: `{'`, `'.join(a['files'])}`. Topics: {', '.join(a['topics'])}" for a in state["areas"]]
    out += ["", "### Checked and safe", "", *bullets([s for b in bodies for s in b["safe"]] + safe)]
    missed = [s for b in bodies for s in b["not_checked"]] + state["left_out"]
    out += ["", "### Not checked", "", *bullets(missed)]
    out += ["- Known CVEs of the packages. Only a scanner tool finds them."]
    out += [f"- Topics that no area has: {', '.join(unread)}"] * bool(unread)
    return "\n".join(out) + "\n"


def tally(found: list[dict]) -> str:
    counts = [(s, sum(f["severity"] == s for f in found)) for s in SEVERITY]
    return ", ".join(f"{n} {s}" for s, n in counts if n) or "No finding"


def need_same_files(scan: Scan, state: dict, allow: list[str]) -> None:
    old, new = state["files"], spec.snapshot(scan)
    changed = [f for f in sorted(set(old) | set(new)) if old.get(f) != new.get(f) and f not in allow]
    if changed:
        raise Stop("\n".join(f"CHANGED {f} is not as it was before the scan" for f in changed))


def cmd_report(root: Path, a) -> None:
    scan = Scan(root, a.name)
    state = scan.load()
    read = [read_area(scan, area["name"]) for area in state["areas"]]
    if errors := [e for _, found in read for e in found]:
        raise Stop("\n".join(errors))
    bodies = [body for body, _ in read]
    found: list[dict] = []
    for body in bodies:
        for n, f in enumerate(body["findings"], 1):
            f.update(area=body["area"], key=f"{body['area']}-{n}")
            found.append(f)
    waits, safe, failed = [], [], []
    for f in [f for f in found if f["proof"]["kind"] == "app"]:
        result, text = app_result(scan, f)
        if not result:
            waits.append(text)
        elif result == "pass":
            safe.append(f"{f['title']}: the app refuses it. {text}")
            found.remove(f)
        elif result == "blocked":
            no_proof(f, f"The app did not run: {text}")
        else:
            f["proof"]["saw"] = text
    if waits:
        print("\n".join([*waits, "Start spec-e2e with each line, one after the other. Then run this command again."]))
        return
    for f in [f for f in found if f["proof"]["kind"] == "command"]:
        if reason := run_proof(scan, f):
            failed.append(f'NOT PROVEN {f["area"]}: "{f["title"]}": {reason}.')
            no_proof(f, f"The proof did not work: {reason}")
    need_same_files(scan, state, a.allow)
    if failed and not a.final:
        raise Stop("\n".join(failed))
    found = merged(found)
    for n, f in enumerate(found, 1):
        f["id"] = f"S{n}"
    report = scan.dir / "report.md"
    report.write_text(render(scan, state, found, bodies, safe), encoding="utf-8")
    shutil.rmtree(scan.work)
    print(f"DONE {scan.name}\nSAY {tally(found)}. {spec.link(scan, report)}")
    for f in found:
        print(f"{f['id']} {f['severity']}: {f['title']} ({f['where']})")


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Write the briefs and the report of one security scan.")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("new", help="write one brief for each area")
    c.add_argument("scope", help='a short name, for example "codebase" or "checkout"')
    c.add_argument("--plan", required=True, choices=["-"], help="read the plan as JSON from standard input")
    c.set_defaults(fn=cmd_new)
    c = sub.add_parser("report", help="check the findings, run the proofs and write report.md")
    c.add_argument("name")
    c.add_argument("--final", action="store_true", help=f"a finding whose proof does not work becomes {NOTE}")
    c.add_argument("--allow", action="append", default=[], metavar="FILE", help="a file that the user changed")
    c.set_defaults(fn=cmd_report)
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    try:
        a.fn(spec.repo_root(), a)
        return 0
    except Stop as e:
        print(e)
        return e.code


if __name__ == "__main__":
    with contextlib.suppress(AttributeError, ValueError):  # "| head" must not cause a traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())

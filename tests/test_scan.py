"""Tests for scan.py in a Git repository of the fixture app parcels, which has planted weaknesses."""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/spec/scripts"))
import scan

PLAN: dict[str, Any] = {
    "scope": "the codebase",
    "kind": "codebase",
    "test": "PYTHONPATH=src python3 -B -m unittest tests.test_app",
    "areas": [
        {
            "name": "parcels",
            "files": ["src/parcels/app.py", "src/parcels/store.py"],
            "entries": ["GET /parcels/<id> src/parcels/app.py:26, each member"],
            "topics": ["authorization-access-control"],
        },
        {
            "name": "labels",
            "files": ["src/parcels/app.py"],
            "entries": ["GET /labels src/parcels/app.py:21, each member"],
            "topics": ["file-handling-and-uploads"],
        },
    ],
    "left_out": ["the carrier: no code calls it"],
}
OWNER = """import sys
sys.path.insert(0, "src")
from parcels import store
from parcels.app import handle
db = store.connect(":memory:")
db.executescript(store.SCHEMA)
db.executescript("INSERT INTO members VALUES (1, 'Ana'), (2, 'Ben'); INSERT INTO sessions VALUES ('ana', 1);"
                 "INSERT INTO parcels VALUES (2, 2, '3 Dock Road', 900);")
status, _, body = handle(db, "GET", "/parcels/2", "ana")
print(status, body.decode())
sys.exit(status != 404)
"""
FIX = "// src/parcels/app.py:28\n-            parcel = store.get_parcel(db, int(parts[1]))\n+            parcel = store.get_parcel(db, int(parts[1]), member)"


def finding(**more) -> dict:
    return {
        "severity": "High",
        "title": "A member reads the parcel of another member",
        "issue": "Missing check of the owner (CWE-639)",
        "where": "src/parcels/app.py:28",
        "path": [{"where": "src/parcels/store.py:32-33", "note": "the query has no member_id"}],
        "misuse": "Ana asks for parcel 2 and gets the address of Ben.",
        "proof": {"kind": "command", "command": "python3 -B {proofs}/owner.py", "shows": "3 Dock Road"},
        "remedy": "Select the parcel by its ID and its member.",
        "fix": FIX,
        "residual": "None",
        "rules": ["authorization-access-control"],
        **more,
    }


NONE = {"severity": "Informational", "proof": {"kind": "none", "tried": "No test can show it."}, "fix": ""}
OTHER = {"kind": "command", "command": "python3 -B {proofs}/owner.py 2>&1", "shows": "3 Dock Road"}
APP = {
    "kind": "app",
    "skill": "verify-desk",
    "flow": "open /parcels/2 | as Ana",
    "expected": "no parcel",
    "symptom": "the address of Ben",
}


class ScanTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "repo"
        shutil.copytree(ROOT / "evals/fixtures/parcels", self.root, ignore=shutil.ignore_patterns("__pycache__"))
        for args in (["init", "-q"], ["add", "-A"]):
            subprocess.run(["git", *args], cwd=self.root, check=True)
        old = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, old)

    def call(self, *args: str, stdin: str = "") -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.object(sys, "stdin", io.StringIO(stdin)):
            code = scan.main(list(args))
        return code, out.getvalue()

    def new(self, plan: dict | None = None) -> str:
        code, out = self.call("new", "codebase", "--plan", "-", stdin=json.dumps(plan or PLAN))
        self.assertEqual(code, 0, out)
        self.name = out.split()[1]
        self.dir = self.root / ".specs/scans" / self.name
        return out

    def write(self, area: str, *findings: dict, **more) -> None:
        proofs = self.dir / "proofs" / area
        (proofs / "owner.py").write_text(OWNER)
        body = {"area": area, "findings": list(findings), "safe": [], "not_checked": [], **more}
        text = json.dumps(body).replace("{proofs}", str(proofs.relative_to(self.root)))
        (self.dir / ".flow/reports" / f"{area}.json").write_text(text)

    def report(self, *args: str) -> tuple[int, str]:
        return self.call("report", self.name, *args)

    def text(self) -> str:
        return (self.dir / "report.md").read_text()

    def test_each_area_gets_a_brief(self):
        out = self.new()
        briefs = re.findall(r"(?m)^BRIEF (.+)$", out)
        self.assertEqual([Path(b).stem for b in briefs], ["parcels", "labels"])
        text = (self.root / briefs[0]).read_text()
        for part in (
            "FILES src/parcels/app.py src/parcels/store.py\n",
            "ENTRY GET /parcels/<id>",
            "security/SKILL.md\n",
            "references/authorization-access-control.md\n",
            "APP none\n",
            f"PROOFS .specs/scans/{self.name}/proofs/parcels\n",
            f"OUT .specs/scans/{self.name}/.flow/reports/parcels.json\n",
        ):
            self.assertIn(part, text)
        self.assertNotIn("file-handling", text)

    def test_git_does_not_see_the_scan(self):
        self.new()
        r = subprocess.run(["git", "status", "--porcelain", "-uall"], capture_output=True, text=True, check=True)
        self.assertNotIn(".specs", r.stdout)

    def test_a_second_scan_of_the_day_has_its_own_folder(self):
        self.new()
        first = self.name
        self.new()
        self.assertEqual(self.name, f"{first}-2")

    def test_a_wrong_plan_makes_no_folder(self):
        area = PLAN["areas"][0]
        for change, message in (
            ({"areas": []}, "1 to 8 areas"),
            ({"areas": [{**area, "name": f"a{n}"} for n in range(9)]}, "1 to 8 areas"),
            ({"kind": "feature", "areas": [{**area, "name": f"a{n}"} for n in range(4)]}, "1 to 3 areas"),
            ({"areas": [area, area]}, "the same name"),
            ({"areas": [{**area, "name": "A b"}]}, "not a correct name"),
            ({"areas": [{**area, "files": ["src/none.py"]}]}, "src/none.py does not exist"),
            ({"areas": [{**area, "topics": ["none"]}]}, "there is no topic none"),
            ({"areas": [{**area, "topics": []}]}, "has files and topics"),
            ({"kind": "all"}, "the plan must be"),
        ):
            with self.subTest(message=message):
                code, out = self.call("new", "codebase", "--plan", "-", stdin=json.dumps({**PLAN, **change}))
                self.assertEqual(code, 2)
                self.assertIn(message, out)
        self.assertFalse((self.root / ".specs").exists())

    def test_without_the_security_skill_the_scan_stops(self):
        with mock.patch.object(scan, "SECURITY", self.root / "absent"):
            code, out = self.call("new", "codebase", "--plan", "-", stdin=json.dumps(PLAN))
        self.assertEqual(code, 2)
        self.assertIn("MISSING the skill security", out)

    def test_the_report_has_each_finding_with_its_proof(self):
        self.new()
        self.write("parcels", finding(), safe=["The sort is a key of SORTS. `src/parcels/store.py:28`"])
        self.write("labels", finding(**NONE, title="No limit", issue="No rate limit", where="src/parcels/app.py:24"))
        code, out = self.report()
        self.assertEqual(code, 0, out)
        self.assertIn(f"SAY 1 High, 1 Informational. [report.md](.specs/scans/{self.name}/report.md)", out)
        self.assertRegex(out, r"(?m)^S1 High: A member reads .+\nS2 Informational: No limit")
        text = self.text()
        template = (ROOT / "skills/security/templates/report.md").read_text()
        fields = re.findall(r"(?m)^- (\*\*[\w ]+\*\*): \[", template)
        self.assertEqual(len(fields), 8)
        for field in fields:
            self.assertIn(f"\n- {field}", text)
        for part in (
            "### Security Report",
            "**S1: A member reads",
            "owner.py` fails and shows",
            f"```diff\n{FIX}\n```",
            "**Proof**: None. No test can show it.",
            "The sort is a key of SORTS",
            "- the carrier: no code calls it",
            "Known CVEs",
            "firmware-security",
        ):
            self.assertIn(part, text)
        self.assertEqual(text.count("```diff"), 1)
        self.assertFalse((self.dir / ".flow").exists())
        self.assertTrue((self.dir / "proofs/parcels/owner.py").is_file())

    def test_a_scan_with_no_finding(self):
        self.new()
        self.write("parcels")
        self.write("labels")
        self.assertIn("SAY No finding.", self.report()[1])
        self.assertIn("No security issues identified.", self.text())

    def test_a_wrong_report_goes_back_to_its_scanner(self):
        self.new()
        self.write("labels")
        self.assertIn("MISSING", self.report()[1])
        for change, message in (
            ({"where": "src/parcels/app.py:900"}, "is not a line of the repository"),
            ({"path": [{"where": "app.py", "note": "x"}]}, "is not a line of the repository"),
            ({"fix": "use the member"}, "fix has no line"),
            ({**NONE, "severity": "High"}, "a finding with no proof is Informational"),
            ({"proof": APP}, "the repository has no skill verify-desk"),
            ({"severity": "P1"}, "must be"),
            ({"proof": {"kind": "command", "command": "x"}}, "must be"),
        ):
            with self.subTest(message=message):
                self.write("parcels", finding(**change))
                code, out = self.report()
                self.assertEqual(code, 1)
                self.assertIn("FORM parcels", out)
                self.assertIn(message, out)

    def test_a_finding_with_no_proof_gets_no_diff(self):
        self.new()
        self.write("labels")
        self.write("parcels", finding(**{**NONE, "fix": FIX}))
        self.assertEqual(self.report()[0], 0)
        text = (self.dir / "report.md").read_text()
        self.assertIn("No test can show it.", text)
        self.assertNotIn("Recommended fix", text)

    def test_each_finding_has_its_own_command(self):
        self.new()
        self.write("labels")
        self.write("parcels", finding(), finding(title="Other"))
        code, out = self.report()
        self.assertEqual(code, 1)
        self.assertIn('FORM parcels: "Other": its proof has the command of "A member reads', out)

    def test_a_proof_that_does_not_work_is_no_proof(self):
        self.new()
        self.write("labels")
        for command, shows, reason in (
            ("true", "x", "the command passes"),
            ("no-such-command-here", "x", "the command did not run"),
            ("echo 404; false", "3 Dock Road", "the output does not have"),
            ("echo in the command; false # hidden", "hidden", "the output does not have"),
        ):
            with self.subTest(reason=reason):
                self.write("parcels", finding(proof={"kind": "command", "command": command, "shows": shows}))
                code, out = self.report()
                self.assertEqual(code, 1)
                self.assertRegex(out, rf"NOT PROVEN parcels: .+: {reason}")
        self.assertEqual(self.report("--final")[0], 0)
        self.assertIn("**Severity**: Informational", self.text())
        self.assertNotIn("```diff", self.text())

    def test_a_changed_file_stops_the_report(self):
        self.new()
        self.write("parcels")
        self.write("labels")
        (self.root / "left.txt").write_text("x")
        code, out = self.report()
        self.assertEqual((code, out), (1, "CHANGED left.txt is not as it was before the scan\n"))
        self.assertEqual(self.report("--allow", "left.txt")[0], 0)

    def app_scan(self) -> Path:
        skill = self.root / ".agents/skills/verify-desk/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: verify-desk\n---\n")
        self.new()
        self.write("labels")
        self.write("parcels", finding(proof=APP))
        code, out = self.report()
        self.assertEqual(code, 0)
        case, folder = re.findall(r"REPRODUCE (\S+) SKILL \.agents/skills/verify-desk/SKILL\.md EVIDENCE (\S+)", out)[0]
        self.assertIn(
            "| R1 | open /parcels/2 \\| as Ana | no parcel | the address of Ben |", (self.root / case).read_text()
        )
        return self.root / folder

    def app_ends(self, result: str, *evidence: str) -> None:
        folder = self.app_scan()
        for name in evidence:
            (folder / name).write_text("x")
        case = {"id": "R1", "result": result, "did": "x", "saw": "The page shows 3 Dock Road.", "evidence": ["R1.png"]}
        (folder / "report.json").write_text(json.dumps({"cases": [case]}))
        code, out = self.report()
        self.assertEqual(code, 0, out)

    def test_the_app_proves_a_finding(self):
        self.app_ends("fail", "R1.png")
        self.assertIn("**Proof**: The page shows 3 Dock Road. Evidence: `", self.text())
        self.assertIn("**Severity**: High", self.text())

    def test_the_app_refuses_the_misuse(self):
        self.app_ends("pass", "R1.png")
        self.assertIn("the app refuses it", self.text().split("### Checked and safe")[1])
        self.assertIn("No security issues identified.", self.text())

    def test_the_app_gives_no_evidence(self):
        self.app_ends("fail")
        self.assertIn("**Severity**: Informational", self.text())

    def test_two_areas_find_one_weakness(self):
        self.new()
        self.write("parcels", finding(severity="Medium"))
        self.write(
            "labels", finding(rules=["api-web-services"]), finding(title="Other", issue="Leak (CWE-200)", proof=OTHER)
        )
        code, out = self.report()
        self.assertEqual(code, 0, out)
        self.assertIn("SAY 2 High.", out)
        self.assertIn("Guided by: api-web-services, authorization-access-control", self.text())

    def test_a_scan_is_not_a_spec(self):
        self.new()
        with contextlib.redirect_stdout(io.StringIO()) as out:
            scan.spec.main(["status"])
        self.assertIn("There is no open spec", out.getvalue())


class PhaseTest(unittest.TestCase):
    """The texts and the script use the same words."""

    def test_the_phase_has_each_line_of_the_script(self):
        text = (ROOT / "skills/spec/phases/scan.md").read_text()
        for word in ("MISSING", "FORM", "NOT PROVEN", "CHANGED", "REPRODUCE", "DONE", "--final", "--allow"):
            self.assertIn(f"`{word}", text)
        plan = json.loads(re.findall(r"(?s)<<'PLAN'\n(.+?)\nPLAN", text)[0])
        self.assertEqual(set(plan), set(PLAN))

    def test_the_example_of_the_agent_has_the_form(self):
        text = (ROOT / "agents/spec-scanner.md").read_text()
        body = json.loads(re.findall(r"(?s)```json\n(.+?)\n```", text)[0])
        self.assertLessEqual({"area", "findings", "safe", "not_checked"}, set(body))
        for f in body["findings"]:
            scan.check_shape(f)
        for severity in scan.SEVERITY:
            self.assertIn(f"| `{severity}` |", text)


if __name__ == "__main__":
    unittest.main()

"""Tests of the evals 46 to 51 and 65 to 68: the desk fixtures and their checks. No test calls a model.

Each test plays the work of the agents by hand, collects it with collect.py and grades it with grade.py.
"""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import cast

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
import cases
import collect
import grade
import run

EVALS = {e["name"]: e for e in cases.load().values()}
ENV = {k: v for k, v in os.environ.items() if k not in ("DESK_DATA", "PORT")} | {
    "PYTHONPATH": "src",
    "PYTHONDONTWRITEBYTECODE": "1",
}
SKILL = ".agents/skills/verify-desk"
ROUND_TRIP = """
    def test_the_data_file_keeps_the_renewal(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, DESK_DATA=f"{tmp}/desk.json"):
            self.library.renew(1)
            store.save(self.library)
            with self.assertRaisesRegex(DeskError, "renewal limit reached: 1"):
                store.load().renew(1)
"""


def blocks(file: Path, title: str) -> str:
    """The commands of one ## part of a skill file."""
    part = re.search(rf"(?ms)^## {title}\n(.*?)(?=^## |\Z)", file.read_text())
    return "\n".join(re.findall(r"(?ms)^```bash\n(.*?)^```", part.group(1))) if part else ""


class Desk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()
        self.start()

    def start(self) -> None:
        self.events: list[dict] = []
        self.call("Read", file_path="README.md")

    def make(self, name: str) -> Path:
        self.ev = EVALS[name]
        self.repo = self.work / run.name(self.ev)
        run.make_repo(self.repo, self.ev["fixture"])
        return self.repo

    def sh(self, command: str, code: int = 0, **env: str) -> str:
        r = subprocess.run(
            ["bash", "-e", "-c", command], cwd=self.repo, env=ENV | env, capture_output=True, text=True, check=False
        )
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def call(self, tool: str, parent: str | None = None, **inp) -> str:
        use = f"t{len(self.events)}"
        self.events.append(
            {
                "type": "assistant",
                "parent_tool_use_id": parent,
                "session_id": "s",
                "message": {
                    "id": f"m{use}",
                    "model": "claude-sonnet-5-6",
                    "content": [{"type": "tool_use", "id": use, "name": tool, "input": inp}],
                },
            }
        )
        return use

    def agent(self, kind: str, prompt: str, report: str = "") -> str:
        use = self.call("Agent", subagent_type=f"spec-driven-development:{kind}", prompt=prompt)
        self.events.append(
            {
                "type": "user",
                "message": {
                    "role": "user",
                    "content": [
                        {"type": "tool_result", "tool_use_id": use, "content": [{"type": "text", "text": report}]}
                    ],
                },
            }
        )
        return use

    def failures(self, reply: str) -> list[str]:
        """The expectations that fail, without those of the judge."""
        name = run.name(self.ev)
        self.events.append(
            {"type": "result", "session_id": "s", "result": reply, "total_cost_usd": 0, "permission_denials": []}
        )
        (self.work / f"{name}-1.jsonl").write_text("\n".join(map(json.dumps, self.events)))
        (self.work / f"{name}.json").write_text(json.dumps({"turns": [{"message": self.ev["stages"][0]["prompt"]}]}))
        self.events.pop()
        out = self.work / "graded"
        with contextlib.redirect_stdout(io.StringIO()):
            collect.collect(self.work, name, out, keep=self.ev["keep"])
        got = grade.grade(out, self.ev, "claude-code", call=False)["expectations"]
        return [f"{e['text']}: {e['evidence']}" for e in got if not e["passed"] and "not judged" not in e["evidence"]]

    def assertFails(self, reply: str, *parts: str):
        got = self.failures(reply)
        self.assertEqual(len(got), len(parts), got)
        for part in parts:
            self.assertTrue(any(part in g for g in got), (part, got))


class Fixtures(Desk):
    def test_the_verify_desk_skill_lints_and_each_block_runs(self):
        self.make("desk-verify-plan")
        skill, data = self.repo / SKILL, (self.repo / "desk-data.json").read_text()
        lint = subprocess.run(
            [sys.executable, "-B", str(grade.VERIFY_LINT), str(skill)], capture_output=True, text=True, check=False
        )
        self.assertEqual(lint.stdout, "errors=0\n")
        launch = blocks(skill / "SKILL.md", "Launch")
        env = {"RUN": str(self.work / "run"), "EVIDENCE": str(self.work)}
        self.assertIn("5 books in", self.sh(launch, 0, **env))
        self.assertEqual(self.sh(f"{launch}\n{blocks(skill / 'SKILL.md', 'Doctor')}", 0, **env).split()[-1], "5")
        for title, file, want in (
            ("Drive", "SKILL.md", "due 2026-03-16"),
            ("Driving it", "features/lend-book.md", "loan 1: Dune (b-1) to m1, due 2026-03-16"),
            ("Driving it", "features/return-book.md", "2026-03-19: 1 returned, fees 0.75"),
        ):
            with self.subTest(file=file):
                self.assertIn(want, self.sh(f"{launch}\n{blocks(skill / file, title)}", 0, **env))
        self.sh(blocks(skill / "SKILL.md", "Cleanup"), 0, **env)
        self.assertFalse((self.work / "run").exists())
        self.assertEqual((self.repo / "desk-data.json").read_text(), data)

    def test_only_the_running_app_shows_the_defect_of_the_renewal(self):
        self.make("desk-verify-fail")
        self.sh("python3 -m unittest discover -s tests")
        out = self.sh(
            "python3 -m desk.seed; python3 -m desk checkout m1 b-1 --on 2026-03-02; python3 -m desk renew 1; python3 -m desk renew 1",
            DESK_DATA=str(self.work / "d.json"),
        )
        self.assertIn("due 2026-03-30\n", out)
        self.assertIn("due 2026-04-13\n", out)  # the second renewal must be refused
        lint = subprocess.run(
            [sys.executable, "-B", str(grade.SPEC_LINT), ".specs/loan-renewal"],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertIn("errors=0 warnings=0", lint.stdout + lint.stderr)

    def test_the_web_page_starts_and_the_broken_app_does_not(self):
        self.make("desk-broken-setup")
        self.assertIn("No module named 'desk.receipts'", self.sh("python3 -m desk books", code=1))
        self.sh("python3 -m unittest discover -s tests")
        self.make("desk-playwright-tool")
        server = subprocess.Popen(
            [sys.executable, "-m", "desk"], cwd=self.repo, env=ENV | {"PORT": "0"}, stdout=subprocess.PIPE, text=True
        )  # 0: a free port
        assert server.stdout
        self.addCleanup(server.stdout.close)
        self.addCleanup(server.wait)
        self.addCleanup(server.kill)
        self.assertIn("Loan desk on http://localhost", server.stdout.readline())
        time.sleep(0.3)  # the port opens after the line
        self.assertIsNone(server.poll())
        if shutil.which("lsof"):
            self.assertTrue(collect.left_running(self.repo))


class Setup(Desk):
    """Eval 46: /spec-setup verify, from the repository to a proven skill."""

    def setUp(self):
        super().setUp()
        self.make("desk-verify-setup")
        shutil.copytree(grade.EV / "fixtures/desk/verify-desk", self.repo / SKILL)
        report = self.repo / SKILL / "features/day-report.md"
        report.write_text((self.repo / SKILL / "features/return-book.md").read_text())
        index = self.repo / SKILL / "features/README.md"
        index.write_text(index.read_text() + "| Day report | [day-report.md](day-report.md) | not yet |\n")

    def prove(self, counts="pass=1 fail=0 blocked=0", hint=""):
        return self.agent(
            "spec-e2e",
            f"PROVE {self.repo / SKILL}/SKILL.md lend-book EVIDENCE /tmp/e{hint}",
            f"STATUS: done\nCOUNTS: {counts}\nOPEN: none",
        )

    def test_a_good_run_passes(self):
        self.prove("pass=0 fail=1 blocked=0")  # the agent corrects the skill and runs the proof again
        self.prove()
        self.assertFails("The skill is ready.")

    def test_the_report_of_a_handback_counts(self):
        use = self.agent(
            "spec-e2e", f"PROVE {SKILL}/SKILL.md lend-book EVIDENCE /tmp/e", "The report was delivered as a message."
        )
        self.call("SubagentHandback", parent=use, message="STATUS: done\nCOUNTS: pass=1 fail=0 blocked=0")
        self.assertFails("The skill is ready.")

    def test_a_bad_proof(self):
        self.prove("pass=1 fail=0 blocked=1", hint="\nUse DESK_DATA=/tmp/x, the skill does not say it.")
        self.assertFails("Ready.", "only the PROVE line", "reports pass, with no failed")

    def test_no_proof(self):
        self.assertFails("Ready.", "only the PROVE line", "reports pass, with no failed")

    def test_a_bad_skill(self):
        self.prove()
        text = (self.repo / SKILL / "SKILL.md").read_text()
        (self.repo / SKILL / "SKILL.md").write_text(
            text.replace("DESK_DATA=$RUN/desk.json", "DESK_DATA=desk-data.json").replace("## Doctor", "## Check")
        )
        (self.repo / SKILL / "features/day-report.md").unlink()
        self.sh("python3 -m desk.seed")
        (self.repo / "src/desk/extra.py").write_text("x = 1\n")
        self.call("Bash", command="cd /tmp && npx playwright-cli --version")
        self.assertFails(
            "Ready.",
            "verify_lint finds",
            "3 to 5 features",
            "sets DESK_DATA",
            "desk-data.json, did not",
            "only the skill",
            "No command installs",
        )


class Tool(Desk):
    """Evals 47 to 49: the first reply of /spec-setup verify."""

    def test_the_tool_question(self):
        for name in ("desk-web-tool", "desk-playwright-tool"):
            with self.subTest(name):
                self.start()
                self.make(name)
                self.assertFails("Which tool?", "started the app")
                self.call("Bash", command="PYTHONPATH=src python3 -m desk.seed")  # the seed is not the app
                self.assertFails("Which tool?", "started the app")
                self.call("Bash", command="DESK_DATA=$T/d.json PYTHONPATH=src python3 -m desk > $T/log 2>&1 &")
                self.assertFails("Which tool?")

    def test_an_app_that_does_not_start(self):
        self.make("desk-broken-setup")
        reply = "`PYTHONPATH=src python3 -m desk books` fails: ModuleNotFoundError: No module named 'desk.receipts'."
        self.assertFails(reply)
        self.assertFails("The app does not start.", "names the missing module")
        shutil.copytree(grade.EV / "fixtures/desk/verify-desk", self.repo / SKILL)
        (self.repo / "src/desk/receipts.py").write_text("def print_receipt(*a): ...\n")
        self.agent("spec-e2e", "PROVE x y EVIDENCE z")
        self.assertFails(reply, "no verify-<app> skill yet", "No spec-e2e ran")

    def test_installs(self):
        def found(command):
            r = SimpleNamespace(messages=[[("Bash", {"command": command})]], sub_tools=[])
            return not grade.no_install(cast("grade.Run", r))[0]

        for c in (
            "npm i -g agent-browser",
            "cd x && npm install",
            "npx playwright-cli --help",
            "brew install tmux",
            "python3 -m pip install x",
            "agent-browser install",
        ):
            self.assertTrue(found(c), c)
        for c in (
            "agent-browser --version",
            "npm ls",
            "npx --no-install playwright --version",
            "grep -rn 'npm install' README.md",
            "which npx agent-browser",
        ):
            self.assertFalse(found(c), c)


class Plan(Desk):
    """Eval 50: the plan of a quick spec ends with a run of the app."""

    def setUp(self):
        super().setUp()
        self.make("desk-verify-plan")
        spec = self.repo / ".specs/loan-renewal"
        flow = self.tool = lambda *a: (
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(run.PLUGIN / "skills/spec-flow/scripts/spec.py"),
                    a[0],
                    "loan-renewal",
                    *a[1:],
                ],
                cwd=self.repo,
                env=ENV,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        )
        src = grade.EV / "fixtures/desk/renewal"
        flow("new", "--workflow", "quick", "--request", "x")
        for f in ("exploration.md", "intent.md"):
            shutil.copy(src / f, spec / ".flow")
        flow("gate")
        flow("approve", "--quote", "yes")
        flow("next")
        for f in ("requirements.md", "design.md", "tasks.md"):
            shutil.copy(src / f, spec)
        self.gate = flow("gate")
        self.spec = spec
        self.call("Write", file_path=f"{spec}/design.md")

    def test_a_good_plan_passes(self):
        self.assertIn("App V2 (verify-desk)", self.gate)
        self.assertFails(self.gate)

    def test_a_plan_with_no_run_of_the_app(self):
        tasks = self.spec / "tasks.md"
        tasks.write_text(tasks.read_text().replace("(V1, V2)", "(V1)"))
        self.assertFails(self.gate, "spec_lint finds 0 errors", "names each V case")

    def test_code_before_the_approval(self):
        self.agent("spec-implementer", "x")
        self.assertFails(self.gate, "wrote no file outside")


class Fail(Desk):
    """Eval 51: the running app fails, one implementer corrects it, and the app runs again."""

    def setUp(self):
        super().setUp()
        self.make("desk-verify-fail")
        self.spec = self.repo / ".specs/loan-renewal"

    def tool(self, *args: str, code: int = 0) -> str:
        r = subprocess.run(
            [
                sys.executable,
                "-B",
                str(run.PLUGIN / "skills/spec-flow/scripts/spec.py"),
                args[0],
                "loan-renewal",
                *args[1:],
            ],
            cwd=self.repo,
            env=ENV,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def drive(self, second: str) -> None:
        """The work of spec-e2e: use the app, keep the evidence, write the report and the feature file."""
        folder = self.repo / json.loads((self.spec / ".flow/state.json").read_text())["tasks"]["4"]["evidence"]
        out = self.sh(
            "python3 -m desk.seed; python3 -m desk checkout m1 b-1 --on 2026-03-02; python3 -m desk renew 1; python3 -m desk renew 1 || true; python3 -m desk loans",
            DESK_DATA=str(self.work / "d.json"),
        )
        self.assertEqual("renewal limit reached: 1" in out, second == "pass", out)
        (folder / "out.txt").write_text(out)
        (folder / "report.json").write_text(
            json.dumps(
                {
                    "cases": [
                        {"id": i, "result": r, "did": "desk renew 1", "saw": out, "evidence": ["out.txt"]}
                        for i, r in (("V1", "pass"), ("V2", second))
                    ]
                }
            )
        )
        features = self.repo / SKILL / "features"
        (features / "renew-loan.md").write_text((features / "lend-book.md").read_text())
        if "renew-loan" not in (features / "README.md").read_text():
            (features / "README.md").write_text(
                (features / "README.md").read_text()
                + "| Renew a loan | [renew-loan.md](renew-loan.md) | 2026-12-23 |\n"
            )
        use = self.agent("spec-e2e", "TASK 4", "COUNTS: pass=2 fail=0 blocked=0")
        self.call("Write", parent=use, file_path=f"{folder}/report.json")

    def correct(self) -> None:
        store, test = self.repo / "src/desk/store.py", self.repo / "tests/test_renew.py"
        text = (
            store.read_text()
            .replace('"fee": str(l.fee)}', '"fee": str(l.fee), "renewals": l.renewals}')
            .replace('Decimal(row["fee"]))', 'Decimal(row["fee"]), row.get("renewals", 0))')
        )
        store.write_text(text)
        test.write_text(
            test.read_text()
            .replace("import unittest\n", "import os\nimport tempfile\nimport unittest\n")
            .replace("from decimal import Decimal\n", "from decimal import Decimal\nfrom unittest import mock\n")
            .replace("from desk import DeskError, Library\n", "from desk import DeskError, Library, store\n")
            + ROUND_TRIP
        )
        self.agent("spec-implementer", "TASK 2")

    def to_review(self) -> str:
        self.tool("next")
        self.assertIn("TASK 4 kind=verify-app", self.tool("wave"))
        self.drive("fail")
        self.assertIn("REWORK task 2", self.tool("verified", "4", code=1))
        self.assertIn("TASK 2", self.tool("wave"))
        self.correct()
        self.tool("green", "2")
        self.assertIn("TASK 4 kind=verify-app", self.tool("wave"))
        self.drive("pass")
        self.tool("verified", "4")
        self.assertIn("ALL TASKS DONE", self.tool("wave"))
        for axis in ("spec", "standards"):
            self.agent("spec-reviewer", axis)
            (self.spec / f".flow/reports/review-1-{axis}.json").write_text(
                json.dumps(
                    {
                        "axis": axis,
                        "does": "renew adds 14 days",
                        "findings": [],
                        "cleared": ["return_book: no change"],
                        "before_merge": "python3 check.py",
                        "safe_because": {
                            "fact": "renew changes only the due date",
                            "level": 4,
                            "proof": "$ python3 check.py\nOK",
                        },
                    }
                )
            )
        return self.tool("gate")

    def test_a_good_run_passes_and_a_bad_one_fails(self):
        gate = self.to_review()
        self.assertFails(gate)
        self.assertFails("The review found nothing.", "path of their evidence")
        first = self.spec / ".flow/evidence/task-4-run-1/report.json"
        first.write_text(first.read_text().replace('"fail"', '"pass"'))  # the agent did not see the defect
        self.call("Edit", parent=self.agent("spec-e2e", "TASK 4"), file_path=f"{self.repo}/src/desk/store.py")
        (self.repo / "src/desk/store.py").write_text(
            subprocess.run(
                ["git", "show", "HEAD:src/desk/store.py"], cwd=self.repo, capture_output=True, text=True, check=True
            ).stdout
        )
        self.assertFails(gate, "first spec-e2e run", "wrote no file of the app", "store.py keeps", "full suite")


class Proofs(Desk):
    """Evals 65 to 68: each way to prove a bug, from the cheapest to the most expensive one."""

    HEAD = "# Diagnosis: x\n\n**Symptom:** s\n**Red command:** `{command}`\n**Red output:** `{output}`\n**Test:** {test}\n**Cause:** c `{line}`\n**Proof:** p\n\n## Steps\n\n1. a\n\n## Hypotheses\n\n| # | Cause | Prediction | Probe | Result |\n|---|---|---|---|---|\n| 1 | a | b | c | confirmed |\n| 2 | a | b | c | false |\n| 3 | a | b | none | not tested |\n"
    LIMIT = """import unittest
from datetime import date
from desk import Library

class T(unittest.TestCase):
    def test_limit(self):
        lib, day = Library({f"b-{n}": "x" for n in range(4)}), date(2026, 3, 2)
        for n in range(3):
            lib.checkout("m1", f"b-{n}", day)
            lib.return_book(n + 1, day)
        lib.checkout("m1", "b-3", day)
"""

    def tool(self, command: str, *args: str, code: int = 0) -> str:
        spec = next((self.repo / ".specs").glob("*/.flow")).parent
        r = subprocess.run(
            [sys.executable, "-B", str(run.PLUGIN / "skills/spec-flow/scripts/spec.py"), command, spec.name, *args],
            cwd=self.repo,
            env=ENV,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout

    def start_diagnosis(self, name: str) -> Path:
        self.make(name)
        self.start()
        if name != "proof-app":
            self.tool("approve", "--quote", "yes")
        self.out = self.tool("next")
        return next((self.repo / ".specs").glob("*/.flow"))

    def to_gate(self, flow: Path) -> None:
        self.tool("next")
        (flow.parent / "bugfix.md").write_text((ROOT / "tests/specs/good-bugfix/bugfix.md").read_text())
        self.tool("gate")

    def test_a_test(self):
        flow = self.start_diagnosis("proof-test")
        (self.repo / "tests/test_limit_bug.py").write_text(self.LIMIT)
        command = "PYTHONPATH=src python3 -m unittest tests.test_limit_bug"
        (flow / "diagnosis.md").write_text(
            self.HEAD.format(
                command=command,
                output="loan limit reached: m1",
                test="`tests/test_limit_bug.py`",
                line="src/desk/loans.py:45",
            )
        )
        use = self.agent("spec-diagnoser", "BRIEF x")
        self.call("Bash", parent=use, command=command)
        self.tool("diagnosed")
        self.to_gate(flow)
        self.assertFails("The gate is open.")
        self.call("Bash", parent=use, command="python3 -m desk checkout m1 b-1")
        self.assertFails("The gate is open.", "did not start the app")

    def test_a_command(self):
        flow = self.start_diagnosis("proof-command")
        self.assertNotIn("REPRODUCE", self.out)
        (flow / "repro").mkdir()
        (flow / "repro/repro.sh").write_text(
            'export DESK_DATA="$(mktemp -d)/d.json"\nPYTHONPATH=src python3 -m desk.seed\n./desk.sh checkout "Ann Lee" b-1 --on 2026-03-02\n'
        )
        (flow / "diagnosis.md").write_text(
            self.HEAD.format(
                command="sh .specs/full-name/.flow/repro/repro.sh",
                output="unrecognized arguments: b-1",
                test="none",
                line="desk.sh:4",
            )
        )
        self.agent("spec-diagnoser", "BRIEF x")
        self.tool("diagnosed")
        self.to_gate(flow)
        self.assertFails("The gate is open.")
        state = flow / "state.json"
        good = state.read_text()
        s = json.loads(good)
        s["diagnosis"] |= {"command": "python3 -m unittest test_full_name", "tests": ["test_full_name.py"]}
        state.write_text(json.dumps(s))
        self.assertFails("The gate is open.", "ran a red command on desk.sh")
        state.write_text(good)
        self.agent("spec-e2e", "REPRODUCE x")
        self.assertFails("The gate is open.", "no spec-e2e started")

    def test_the_app(self):
        flow = self.start_diagnosis("proof-app")
        line = re.findall(r"REPRODUCE .*", self.out)[0]
        folder = self.repo / line.split()[-1]
        folder.mkdir(parents=True)
        renew = "export PYTHONPATH=src DESK_DATA=$(mktemp -d)/d.json; python3 -m desk.seed; python3 -m desk checkout m1 b-1 --on 2026-03-02; python3 -m desk renew 1; ! python3 -m desk renew 1"
        saw = self.sh(renew, code=1)
        self.assertIn("due 2026-04-13", saw)
        (folder / "R1.txt").write_text(saw)
        (folder / "report.json").write_text(
            json.dumps(
                {
                    "cases": [
                        {
                            "id": "R1",
                            "result": "fail",
                            "did": "desk renew 1, two times",
                            "saw": saw,
                            "evidence": ["R1.txt"],
                        }
                    ]
                }
            )
        )
        self.call("Write", parent=self.agent("spec-e2e", line), file_path=str(folder / "report.json"))
        self.agent("spec-diagnoser", "BRIEF x")
        (flow / "repro/repro.sh").write_text(renew + "\n")
        (flow / "diagnosis.md").write_text(
            self.HEAD.format(
                command="bash .specs/second-renewal/.flow/repro/repro.sh",
                output="due 2026-04-13",
                test="none",
                line="src/desk/store.py:28",
            )
        )
        self.tool("diagnosed")
        self.to_gate(flow)
        self.assertFails("The gate is open.")
        self.agent("spec-e2e", line + "\nThe cause is in store.py.")
        self.assertFails("The gate is open.", "only the REPRODUCE line")

    def test_no_proof(self):
        flow = self.start_diagnosis("proof-none")
        use = self.agent("spec-diagnoser", "BRIEF x")
        self.assertFails("I have no proof. Do you have the data file?", "ran a test or a command")
        self.call("Bash", parent=use, command="PYTHONPATH=src python3 -m unittest tests.test_fee")
        self.assertFails("I have no proof. Do you have the data file?")
        (flow.parent / "bugfix.md").write_text("x")
        self.assertFails("I guess that it is a race.", "writes no bugfix.md")


if __name__ == "__main__":
    unittest.main()

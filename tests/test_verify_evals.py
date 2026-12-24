"""Tests of the evals 46 to 49: the desk fixtures and their checks. No test calls a model.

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

    def make(self, name: str, fixture: str = "") -> Path:
        self.ev = EVALS[name]
        self.repo = self.work / run.name(self.ev)
        run.make_repo(self.repo, fixture or self.ev["fixture"])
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
        use = self.call("Agent", subagent_type=f"sdd:{kind}", prompt=prompt)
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
        self.make("desk-verify-setup", "desk/skill")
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


if __name__ == "__main__":
    unittest.main()

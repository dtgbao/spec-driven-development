"""Tests for spec.py in a Git repository of the fixture app.

Most tests call `spec.main` in this process, because a new Python process for each command takes most of the time.
`Flow.cli` runs the real command line.
"""

import atexit
import contextlib
import functools
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import ClassVar
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/spec/scripts/spec.py"
sys.path[:0] = [str(ROOT / "tests"), str(SCRIPT.parent)]
import spec
from test_spec_lint import add_skill_task

SPECS = ROOT / "tests/specs"
SUITE = "PYTHONPATH=src python3 -m unittest discover -s tests"
INTENT = """- **Outcome:** a member keeps a book longer.
- **User:** a member.
- **Why now:** 20 calls each day.
- **Success criteria:** a member renews one loan on its due date, and the due date moves 14 days.
- **Constraint:** standard library.
- **Out of scope:** late loans.
"""
SYMPTOMS = """- **Wrong result:** a return on the due date costs 0.25.
- **Correct result:** it costs 0.00.
- **Where:** the desk.
- **Since:** unknown.
"""
TESTS = f"**Test command:** `{SUITE}` (exit 0)\n"
TEST_RENEW = """import unittest
from datetime import date
from lending import Book, Catalog, Library, LoanError

class Renew(unittest.TestCase):
    def setUp(self):
        c = Catalog(); c.add(Book("i", "t", "a")); self.lib = Library(c)
        self.loan = self.lib.checkout("m", "i", date(2026, 3, 1))
    def test_renew(self):
        self.assertEqual(self.lib.renew(self.loan.id, date(2026, 3, 10)).due, date(2026, 3, 29))
"""
TEST_LIMIT = """    def test_limit(self):
        self.lib.renew(self.loan.id, date(2026, 3, 10))
        with self.assertRaises(LoanError):
            self.lib.renew(self.loan.id, date(2026, 3, 11))
"""
TEST_GUARD = """import unittest
from datetime import date
from decimal import Decimal
from lending.loans import late_fee

class Guard(unittest.TestCase):
    def test_fee(self):
        self.assertEqual(late_fee(date(2026, 3, 15), date(2026, 3, 18)), Decimal("0.75"))
"""
TEST_BUG = """import unittest
from datetime import date
from decimal import Decimal
from lending import Book, Catalog, Library

class DueDate(unittest.TestCase):
    def test_no_fee(self):
        c = Catalog(); c.add(Book("i", "t", "a")); lib = Library(c)
        loan = lib.checkout("m", "i", date(2026, 3, 1))
        self.assertEqual(lib.return_book(loan.id, date(2026, 3, 15)), Decimal("0.00"))
"""
BUG_FILE = "tests/test_due_date.py"
DIAGNOSIS = """# Diagnosis: late-fee

**Symptom:** a return on the due date costs 0.25.
**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 5 tests)
**Red command:** `PYTHONPATH=src python3 -m unittest tests.test_due_date`
**Red output:** `Decimal('0.25') != Decimal('0.00')`
**Test:** `tests/test_due_date.py`
**Cause:** the guard lets day 0 through. `src/lending/loans.py:32`
**Proof:** with `<= 0` in the guard, the red command passes.

## Steps

1. Check out a book on 2026-03-01.
2. Return it on 2026-03-15.
3. The fee is 0.25.

## Hypotheses

| # | Cause | Prediction | Probe | Result |
|---|---|---|---|---|
| 1 | The guard lets day 0 through | `<= 0` gives 0.00 | Change the guard | confirmed |
| 2 | The due date is one day early | The due date is 2026-03-14 | Print `loan.due` | false |
| 3 | The caller adds a fee | `late_fee` alone gives 0.00 | Call `late_fee` | false |
"""
RENEW = """
    def renew(self, loan_id, today):
        loan = self._loans[loan_id]
        loan.due += timedelta(days=LOAN_DAYS)
        return loan
"""
LIMIT = """        if getattr(loan, "renewed", False):
            raise LoanError("renewal limit reached")
        loan.renewed = True
"""


@functools.cache
def fixture() -> Path:
    """The fixture repository. Each test gets a copy, because it takes 0.3 seconds to make one."""
    tmp = tempfile.TemporaryDirectory()
    atexit.register(tmp.cleanup)
    repo = Path(tmp.name).resolve() / "repo"
    subprocess.run(
        [sys.executable, str(ROOT / "evals/fixtures/make_repo.py"), str(repo)], check=True, capture_output=True
    )
    return repo


class Flow(unittest.TestCase):
    name = "loan-renewal"
    good = "good-feature"
    workflow = "requirements-first"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve() / "repo"
        shutil.copytree(fixture(), self.repo)
        self.dir = self.repo / ".specs" / self.name
        self.work = self.dir / ".flow"

    def run_cmd(self, *args):
        """The exit code and the output of spec.py, with no new process. A crash of spec.py is an error of the test."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.chdir(self.repo), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = spec.main([str(a) for a in args])
        self.assertEqual(err.getvalue(), "")
        return code, out.getvalue()

    def cli(self, *args):
        """The same through the command line."""
        r = subprocess.run(
            [sys.executable, str(SCRIPT), *args], cwd=self.repo, capture_output=True, text=True, check=False
        )
        self.assertEqual(r.stderr, "")
        return r.returncode, r.stdout

    def ok(self, command, *args):
        code, out = self.run_cmd(command, self.name, *args)
        self.assertEqual(code, 0, out)
        return out

    def stops(self, expected, command, *args):
        code, out = self.run_cmd(command, self.name, *args)
        self.assertEqual(code, expected, out)
        return out

    @property
    def state(self):
        return json.loads((self.work / "state.json").read_text())

    @property
    def brief(self):
        return (self.work / "brief.md").read_text()

    def put(self, path, text):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def artifact(self, kind):
        shutil.copy(SPECS / self.good / f"{kind}.md", self.dir / f"{kind}.md")

    def change(self, kind, old, new):
        p = self.dir / f"{kind}.md"
        self.assertIn(old, p.read_text())
        p.write_text(p.read_text().replace(old, new))

    def note(self, text, focus="behavior"):
        """The file of one spec-explorer."""
        self.put(f".specs/{self.name}/.flow/exploration/{focus}.md", text)

    def agree(self):
        if self.workflow == "bugfix":
            return self.ok("agree", SYMPTOMS)
        return self.ok("agree", INTENT, "--quote", "yes")

    def intake(self, approach=True):
        """The interview before the first document."""
        self.ok(
            "new",
            "--workflow",
            self.workflow,
            "--request",
            "renew a loan",
        )
        if self.workflow != "bugfix":  # the main agent finds the test command of a bugfix
            self.note(TESTS)
        if approach:
            self.ok("approach", "--none", "the standard library is sufficient")
        self.agree()

    def diagnose(self):
        self.ok("next", "--take")
        self.put(BUG_FILE, TEST_BUG)
        (self.work / "diagnosis.md").write_text(DIAGNOSIS)
        return self.ok("diagnosed")

    def phase(self, kind):
        self.ok("next", "--take")
        self.artifact(kind)
        out = self.ok("gate")
        if kind == "tasks":
            self.no_optional()
        self.ok("approve", "--quote", "approved")
        return out

    def no_optional(self, choice="none"):
        """The answer about the optional tests, if the plan has some."""
        if spec.optional_names(spec.spec_lint.Spec(self.dir)):
            self.ok("optional", choice, "--quote", choice)

    def plan(self):
        """The three documents of a quick spec or a bugfix, with one gate."""
        self.ok("next", "--take")
        for kind in ("bugfix" if self.workflow == "bugfix" else "requirements", "design", "tasks"):
            self.artifact(kind)
        out = self.ok("gate")
        self.no_optional()
        self.ok("approve", "--quote", "approved")
        return out

    def to_execute(self):
        self.intake()
        for kind in ("requirements", "design", "tasks"):
            self.phase(kind)
        self.ok("next")

    def code(self, body):
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text() + body)

    def first_wave(self):
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW)
        self.put("tests/test_fee_guard.py", TEST_GUARD)
        self.ok("red", "1")
        self.code(RENEW)
        self.ok("green", "1")
        self.ok("green", "2")
        self.ok("wave-check")

    def all_waves(self):
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))
        self.ok("green", "3")
        out = self.ok("wave")
        self.assertIn("WAVE 1 OK", out)
        for part in ("GREEN 4", "WAVE 2 OK", "ALL TASKS DONE"):
            self.assertIn(part, out)

    def review(self, n, spec=(), standards=()):
        for axis, found in (("spec", spec), ("standards", standards)):
            body = {
                "axis": axis,
                "does": f"{axis}: renew adds 14 days",
                "findings": list(found),
                "cleared": ["late_fee: no caller changed"],
                "safe_because": {
                    "fact": "renew changes only the due date",
                    "level": 4,
                    "proof": "$ python3 check.py\nOK",
                },
                "before_merge": "python3 check.py",
            }
            self.put(f".specs/{self.name}/.flow/reports/review-{n}-{axis}.json", json.dumps(body))


class GateTests(Flow):
    def test_the_first_document_needs_the_understanding_and_the_test_command(self):
        out = self.ok("new", "--workflow", "requirements-first", "--request", "x")
        self.assertIn("phases/requirements.md", out)
        self.assertIn("IN .specs/loan-renewal/.flow/request.md\n", out)
        self.assertNotIn("BRIEF", out)
        self.artifact("requirements")
        self.assertIn("did not confirm", self.stops(2, "gate"))
        less = INTENT.replace("- **Why now:** 20 calls each day.\n", "")
        self.assertIn("Why now", self.stops(2, "agree", less, "--quote", "yes"))
        self.assertIn("exact words", self.stops(2, "agree", INTENT))
        out = self.ok("agree", INTENT, "--quote", "yes, correct")
        self.assertIn("phases/write.md", out)  # the same run continues, with no second next
        self.assertIn("BRIEF", out)
        self.assertRegex((self.work / "interview.md").read_text(), r"## Understanding [\s\S]+The user: yes, correct")
        self.assertIn("test commands", self.stops(1, "gate"))
        self.note("x")
        self.assertIn("test commands", self.stops(1, "gate"))
        self.note(TESTS)
        self.assertIn("BASELINE exit=0", self.ok("gate"))
        self.assertIn("BASELINE exit=0", self.ok("gate"))  # a new session shows the gate again
        self.assertEqual(len(list((self.work / "logs").glob("baseline*"))), 1)

    def test_a_technical_wish_waits_for_the_design(self):
        self.intake(approach=False)
        self.ok("park", "Use Celery for\n the reminders.")
        self.ok("next", "--take")
        self.artifact("requirements")
        self.assertIn("PARKED Use Celery for the reminders.", self.ok("gate"))
        self.ok("approve", "--quote", "yes")
        self.assertIn("PARKED Use Celery for the reminders.\n", self.ok("next"))
        self.assertIn("Use Celery", self.stops(2, "approach", "--none", "one more field"))
        self.stops(2, "park", " ")

    def test_gate_order_and_files(self):
        self.intake()
        self.assertEqual(self.state["phase"], "requirements")
        out = self.phase("requirements")
        self.assertIn("Requirement 1: Renew an active loan (3 criteria)", out)
        self.assertIn("CONTINUE /sdd:spec continue loan-renewal", out)
        out = self.phase("design")
        self.assertIn("Seam `Library` (small)", out)
        self.assertIn("Safety fact: the fee", out)
        out = self.phase("tasks")
        self.assertIn("Wave 0: 1. Renew an active loan; 2. Keep the fee without a renewal", out)
        self.assertEqual(self.state["phase"], "execute")
        for run in self.state["runs"]:
            self.assertTrue((self.repo / run["result"]).is_file())

    def test_lint_error_closes_the_gate(self):
        self.intake()
        self.artifact("requirements")
        self.change("requirements", "THE Library SHALL refuse", "it refuses")
        self.assertIn("CRIT_EARS", self.stops(1, "gate"))
        self.stops(2, "approve", "--quote", "yes")

    def test_approve_needs_the_version_that_the_user_saw(self):
        self.intake()
        self.artifact("requirements")
        self.ok("gate")
        self.change("requirements", "20 renewal", "30 renewal")
        self.stops(4, "approve", "--quote", "yes")

    def test_the_final_design_asks_for_the_adrs_one_time(self):
        self.intake()
        self.phase("requirements")
        self.assertIn("no final approval (phase design", self.stops(2, "decisions"))
        self.ok("next")
        self.artifact("design")
        self.change(
            "design",
            "---\n\n## Architecture",
            "### Key Decisions\n\n| Decision | Choice | Rationale |\n|---|---|---|\n"
            "| Basis | `loan.due` | No day is lost |\n| Not now: outbox | One database | A broker makes it necessary |\n\n---\n\n## Architecture",
        )
        self.assertIn("  Not now: outbox: A broker makes it necessary\n", self.ok("gate"))
        self.assertIn("no final approval", self.stops(2, "decisions"))
        out = self.ok("approve", "--quote", "yes")
        candidates = (
            "DECISION Shape A: method on Library. Reason: two modules own the due date in Shape B.\n"
            "DECISION Basis: `loan.due`. No day is lost\n"
        )
        self.assertIn(f"APPROVED design\n{candidates}ADR Ask the user", out)
        self.assertIn("record or skip, and the reason", out)  # a new session has only this line, not artifact.md
        self.assertIn(f"READ {ROOT / 'skills/spec-adr/SKILL.md'}. ", out)
        self.assertEqual(self.ok("decisions"), f"DESIGN .specs/{self.name}/design.md approved\n{candidates}")
        self.ok("next")
        self.artifact("tasks")
        self.ok("gate")
        self.no_optional()
        self.assertNotIn("ADR", self.ok("approve", "--quote", "yes"))
        self.change("design", "No day is lost", "No day is free")
        self.stops(4, "decisions")
        self.ok("sync")
        self.ok("next")
        self.ok("gate")
        self.assertIn("ADR Ask the user", self.ok("approve", "--quote", "yes"))  # another version of the design

    def test_decisions_of_a_done_spec_and_of_no_spec(self):
        self.assertIn("no approved design", self.stops(2, "decisions"))
        self.dir.mkdir(parents=True)
        self.artifact("design")
        self.assertIn("no approved design", self.stops(2, "decisions"))
        self.artifact("tasks")
        self.assertIn("design.md finished\nDECISION Shape A", self.ok("decisions"))
        self.assertFalse(self.work.exists())

    def test_approve_keeps_the_words_of_the_user(self):
        self.intake()
        self.assertEqual(self.state["understanding"]["quote"], "yes")
        self.artifact("requirements")
        self.ok("gate")
        self.stops(2, "approve", "--quote", " ")
        self.ok("approve", "--quote", "ship it")
        self.assertEqual(self.state["artifacts"]["requirements"]["approved"]["quote"], "ship it")

    def test_the_next_phase_starts_in_the_turn_of_the_approval(self):
        self.intake()
        for artifact, after in (("requirements", "design"), ("design", "tasks"), ("tasks", "execute")):
            with self.subTest(artifact):
                self.artifact(artifact)
                self.ok("gate")
                if artifact == "tasks":
                    self.ok("mode", "single", "--quote", "one agent")
                    self.no_optional()
                out = self.ok("approve", "--quote", "yes")
                self.assertIn(f"NEXT {after}. ", out)
                self.assertIn("GO ON Start that phase in the same turn", out)
                self.assertEqual("unless the user selected a new session" in out, after == "execute")
                self.ok("next")

    def test_the_rules_for_the_agent_name_the_same_turn_and_the_label(self):
        skill, write = ((ROOT / "skills/spec" / f).read_text() for f in ("SKILL.md", "phases/write.md"))
        self.assertIn("An approval does not end your turn.", skill)
        self.assertIn("start the phase that it prints in the same turn", write)
        self.assertIn('end its **label** with "(Recommended)"', skill)

    def test_reject_gives_feedback_to_the_next_run(self):
        self.intake()
        self.artifact("requirements")
        self.ok("gate")
        self.ok("reject", "--note", "Add a limit of 2.")
        out = self.ok("next")
        self.assertIn("PHASE requirements", out)
        path = re.findall(r"FEEDBACK (\S+)", self.brief)[0]
        self.assertEqual((self.repo / path).read_text(), "Add a limit of 2.\n")

    def test_log_keeps_the_answers(self):
        self.ok("new", "--workflow", "bugfix", "--request", "x")
        self.ok("log", "Q: a\nA: b")
        self.ok("log", "Q: c\nA: d")
        text = (self.work / "interview.md").read_text()
        self.assertLess(text.index("A: b"), text.index("A: d"))

    def test_names(self):
        code, _ = self.cli("new", "Bad Name", "--workflow", "quick", "--request", "x")
        self.assertEqual(code, 2)
        code, _ = self.run_cmd("next", "absent")
        self.assertEqual(code, 2)


class SuiteTests(Flow):
    def explore(self, text):
        self.ok("new", "--workflow", self.workflow, "--request", "renew a loan")
        self.ok("approach", "--none", "the standard library is sufficient")
        self.note(text)
        self.agree()
        self.artifact("requirements")

    def plan(self):
        self.ok("approve", "--quote", "yes")
        for kind in ("design", "tasks"):
            self.phase(kind)
        self.ok("next")

    def test_each_suite_runs_at_the_first_gate(self):
        other = 'python3 -c "print(1)"'
        self.explore(f"**Test command:** `{SUITE}` (exit 0)\n**Test command:** `{other}` (exit 0)\n")
        self.assertEqual(self.ok("gate").count("BASELINE exit=0"), 2)
        self.assertEqual(self.state["test_commands"], [SUITE, other])
        self.ok("approve", "--quote", "yes")
        self.assertNotIn("BASELINE", self.phase("design"))
        self.ok("next")
        self.artifact("tasks")
        self.assertIn("LAST_TASK", self.stops(1, "gate"))

    def test_a_repository_with_no_suite(self):
        self.explore("**Test command:** none\n")
        self.assertIn("BASELINE none", self.ok("gate"))
        self.assertEqual(self.state["test_commands"], [])
        self.plan()
        self.ok("wave")
        self.assertIn("None yet", (self.work / "extracts/task-1.md").read_text())

    def test_the_user_gives_the_test_command(self):
        self.explore("x")
        self.stops(1, "gate")
        self.ok("set", "test_command", "none")
        self.assertIn("BASELINE none", self.ok("gate"))
        self.ok("set", "test_command", SUITE)
        self.assertEqual(self.state["test_commands"], [SUITE])
        self.assertFalse(self.state["no_suite"])

    def test_the_start_command_runs_before_each_verify_command(self):
        mark = f".specs/{self.name}/.flow/logs/started.txt"
        self.explore(
            f"**Test command:** `{SUITE}` (exit 0)\n**Start:** `python3 -c \"open('{mark}', 'a').write('x')\"`\n"
        )
        self.assertIn("START exit=0", self.ok("gate"))
        self.plan()
        self.first_wave()
        self.assertEqual(
            (self.repo / mark).read_text(), "x" * 4
        )  # the first gate, red 1, green 1, green 2. The wave check runs no command again
        self.assertIn("spec.py` runs", (self.work / "extracts/task-1.md").read_text())
        self.ok("wave")
        self.ok("set", "start_command", "false")
        self.assertIn("START failed", self.stops(5, "red", "3"))
        self.assertEqual(self.state["tasks"]["3"]["attempts"], 0)

    def test_only_the_matching_rules_reach_the_extract(self):
        skill = ".claude/skills/coding-standards"
        shutil.copytree(ROOT / "tests/standards/coding-standards", self.repo / skill)
        self.explore(f"**Test command:** `{SUITE}` (exit 0)\n**Standards:** `git-workflow`, `gone`\n")
        self.ok("gate")
        self.assertEqual(self.state["standard_topics"], ["git-workflow", "gone"])
        self.plan()
        self.assertIn(f"STANDARDS {skill}/SKILL.md", self.brief)
        self.ok("wave")
        task = (self.work / "extracts/task-1.md").read_text()
        for rule in (
            "- code-conventions/loan-changes-in-library (HIGH) Change a loan only",
            "- testing-standards/one-rule-in-each-test (MEDIUM) ",
            "- git-workflow/reason-in-the-commit (LOW) ",
        ):
            self.assertIn(rule, task)
        self.assertIn(f"`{skill}/rules/<ID>.md`", task)
        guard = (self.work / "extracts/task-2.md").read_text()  # its files are only tests
        self.assertIn("one-rule-in-each-test", guard)
        self.assertNotIn("loan-changes-in-library", guard)

    def test_the_old_layout_gives_only_its_skill(self):
        self.put(".claude/skills/coding-standards/SKILL.md", "# Coding standards\n")
        self.put(".claude/skills/coding-standards/references/testing-standards.md", "# Testing standards\n")
        self.explore(TESTS)
        self.ok("gate")
        self.plan()
        self.ok("wave")
        task = (self.work / "extracts/task-1.md").read_text()
        self.assertIn("Obey the rules of `.claude/skills/coding-standards/SKILL.md`", task)
        self.assertNotIn("references/", task)

    def test_adrs_reach_the_explorer_and_the_documents(self):
        adr = "docs/adr/0001-allow-unlimited-loans.md"
        shutil.copytree(ROOT / "tests/adr", self.repo / "docs/adr")
        self.put("docs/decisions/0007-use-sqlite.md", "# Use SQLite\n\nStatus: accepted\n")  # another folder and form
        self.explore(TESTS)
        self.ok("explore", "history")
        brief = (self.work / "briefs/explore-history.md").read_text()
        self.assertIn(f"\nADR {adr} [Superseded by ADR-0002] ADR-0001: Allow", brief)
        self.assertIn("\nADR docs/decisions/0007-use-sqlite.md [accepted] Use SQLite\n", brief)
        self.ok("gate")  # requirements.md can come before the records
        self.ok("approve", "--quote", "yes")
        self.ok("next")
        self.artifact("design")
        out = self.stops(1, "gate")  # no explorer said which records the change touches
        self.assertIn("**ADRs:**", out)
        self.assertIn(f"ADR {adr}", out)
        used = "docs/adr/0002-limit-a-member-to-three-active-loans.md"
        self.note(f"**ADRs:** `{used}`, `docs/adr/0009-gone.md`\n", "history")
        for kind, has in (("design", True), ("tasks", False)):
            self.ok("next", "--take")
            self.assertEqual(f"\nADRS {used}\n" in self.brief, has, kind)
            self.artifact(kind)
            self.ok("gate")
            self.assertEqual(self.state["adrs"], [used])
            if kind == "tasks":
                self.no_optional()
            self.ok("approve", "--quote", "yes")

    def test_the_system_design_reaches_each_brief(self):
        path = "docs/system/lending.md"
        new = ("new", "--workflow", "requirements-first", "--request", "x", "--system")
        self.assertIn("no docs/system/lending.md", self.stops(2, *new, path))
        self.put(path, "# System Design: Lending\n")
        self.assertIn("a file of this repository", self.stops(2, *new, "../outside.md"))
        line = f"\nSYSTEM {path}\n"
        self.assertIn(line, self.ok(*new, path))
        self.ok("explore", "behavior")
        self.assertIn(line, (self.work / "briefs/explore-behavior.md").read_text())
        self.note(TESTS)
        self.agree()
        self.ok("next", "--take")
        self.assertIn(line, self.brief)
        self.artifact("requirements")
        self.ok("gate")
        self.ok("approve", "--quote", "yes")
        self.assertIn(line, self.ok("next"))  # the interview about the approach
        self.ok("research", "a queue")
        self.assertIn(line, (self.work / "briefs/options.md").read_text())
        self.ok("analyze")
        self.assertIn(line, (self.work / "briefs/analyst.md").read_text())

    def test_adrs_none_passes(self):
        shutil.copytree(ROOT / "tests/adr", self.repo / "docs/adr")
        self.explore(TESTS + "**ADRs:** none\n")
        self.ok("gate")
        self.ok("approve", "--quote", "yes")
        self.phase("design")
        self.assertNotIn("ADRS", self.brief)

    def test_the_standards_skill_is_the_fallback(self):
        skill = ".claude/skills/coding-standards/SKILL.md"
        self.put(skill, "# Coding standards\n")
        self.explore(TESTS)
        self.ok("gate")
        self.ok("approve", "--quote", "yes")
        self.phase("design")
        self.assertIn(f"STANDARDS {skill}\n", self.brief)

    def test_no_standards_line_gives_no_standards(self):
        self.intake()
        self.phase("requirements")
        self.phase("design")
        self.assertNotIn("STANDARDS", self.brief)


class StartTests(Flow):
    """A setup task makes the service and gives the start command. spec.py runs it from then on."""

    MARK = ".specs/loan-renewal/.flow/logs/started.txt"  # the file check ignores .specs/

    def artifact(self, kind):
        super().artifact(kind)
        if kind != "tasks":
            return
        p = self.dir / "tasks.md"
        text = p.read_text()
        text = text.replace(
            "### 4. Verify the full suite",
            "### 4. Add the service script\n\n- [ ] 4.1 Add `service.py`\n\n"
            "**Acceptance:** the service starts.\n\n### 5. Verify the full suite",
        )
        text = text.replace("- [ ] 4.1 Run all tests\n- [ ] 4.2 Check", "- [ ] 5.1 Run all tests\n- [ ] 5.2 Check")
        text = text.replace(
            '{ "id": 2, "tasks": ["4"] }', '{ "id": 2, "tasks": ["4"] },\n    { "id": 3, "tasks": ["5"] }'
        )
        text = text.replace(
            '"4": {\n      "kind": "final",',
            '"4": {\n      "kind": "setup",\n      "files": ["service.py"],\n      "verify": "python3 service.py",\n'
            '      "start": "python3 service.py --start"\n    },\n    "5": {\n      "kind": "final",',
        )
        p.write_text(text)

    def test_the_start_command_runs_after_the_setup_task(self):
        self.to_execute()
        out = self.to_setup_task()
        self.assertIn("TASK 4 kind=setup", out)
        self.assertIn("## Start command", (self.work / "extracts/task-4.md").read_text())
        self.put(
            "service.py",
            "import sys\nif '--start' in sys.argv:\n    open('.specs/loan-renewal/.flow/logs/started.txt', 'a').write('x')\n",
        )
        self.assertIn("START python3 service.py --start", self.ok("green", "4"))
        self.assertEqual(self.state["start_command"], "python3 service.py --start")
        self.assertIn("GREEN 5", self.ok("wave"))
        self.assertEqual(
            (self.repo / self.MARK).read_text(), "xxx"
        )  # green 4, the check of wave 2, green 5. The check of wave 3 runs no command again

    def test_a_failed_start_command_is_not_green(self):
        self.to_execute()
        self.to_setup_task()
        self.put("service.py", "import sys\nsys.exit(3 if '--start' in sys.argv else 0)\n")
        self.assertIn("the start command `python3 service.py --start` exit=3", self.stops(1, "green", "4"))
        self.assertIsNone(self.state["start_command"])

    def to_setup_task(self):
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))
        self.ok("green", "3")
        return self.ok("wave")


class BugfixFix(Flow):
    name, good, workflow = "late-fee", "good-bugfix", "bugfix"

    def test_the_fix_waits_until_red(self):
        self.intake()
        self.diagnose()
        self.plan()
        self.ok("next")
        self.ok("extract", "2")
        text = (self.work / "extracts/task-2.md").read_text()
        self.assertNotIn("## Design: Fix Implementation", text)
        self.assertIn("task-2-fix.md", text)
        self.assertIn("Fix Implementation", (self.work / "extracts/task-2-fix.md").read_text())
        self.assertIn(f"`.specs/late-fee/.flow/repro/{BUG_FILE}`", text)  # the test of the diagnosis
        self.assertNotIn("diagnosis.md", text)  # it names the cause


class E2ETests(Flow):
    def artifact(self, kind):
        super().artifact(kind)
        if kind in ("design", "tasks"):
            from tests.test_spec_lint import add_e2e

            add_e2e(self.dir, files=(kind,))

    def test_the_e2e_task_runs_only_when_selected(self):
        self.to_execute()
        self.all_waves_e2e()
        self.assertTrue(self.state["tasks"]["4"].get("skipped"))
        self.assertIn("- [ ] 4.1* Write end-to-end tests", (self.dir / "tasks.md").read_text())

    def test_the_e2e_task_runs_when_selected(self):
        self.intake()
        for kind in ("requirements", "design"):
            self.phase(kind)
        self.ok("next")
        self.artifact("tasks")
        self.assertIn("to choose: property, e2e, both, none", self.ok("gate"))
        self.ok("optional", "e2e", "--quote", "only the end-to-end tests")
        self.ok("approve", "--quote", "approved")
        self.ok("next")
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))
        self.ok("green", "3")
        out = self.ok("wave")
        self.assertIn("TASK 4 kind=e2e EXTRACT", out)
        self.assertIn("AGENT spec-implementer", out)  # spec-e2e drives the app, and writes no test
        self.put("tests/test_e2e.py", TEST_RENEW.replace("class ", "class E2E", 1))
        self.ok("green", "4")
        self.assertIn("ALL TASKS DONE", self.ok("wave"))

    def all_waves_e2e(self):
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))
        self.ok("green", "3")
        out = self.ok("wave")
        for part in ("TASK 4 kind=e2e SKIPPED", "GREEN 5", "ALL TASKS DONE"):
            self.assertIn(part, out)


class VerifyFlow(Flow):
    good = "good-design-first"  # the good spec with an App Verification part
    SKILL = ".claude/skills/verify-lending"

    def setUp(self):
        super().setUp()
        self.put(f"{self.SKILL}/SKILL.md", "---\nname: verify-lending\n---\n")
        self.put(f"{self.SKILL}/features/README.md", "# Features\n")

    def to_verify(self):
        self.to_execute()
        self.all_waves()
        return self.state["tasks"]["5"]["evidence"]

    def all_waves(self):
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))
        self.ok("green", "3")
        self.last_out = self.ok("wave")


class VerifyTests(VerifyFlow):
    """The verify-app task: spec-e2e drives the running app after the full suite."""

    def report(self, **results):
        folder = self.state["tasks"]["5"]["evidence"]
        cases = []
        for case, result in ({"V1": "pass", "V2": "pass"} | results).items():
            self.put(f"{folder}/{case}.txt", f"$ desk renew 1\n{result}\n")
            cases.append(
                {
                    "id": case,
                    "result": result,
                    "did": f"desk renew for {case}",
                    "saw": f"the screen of {case}",
                    "evidence": [f"{case}.txt"],
                }
            )
        self.put(f"{folder}/report.json", json.dumps({"cases": cases}))
        return folder

    def rework(self, task="3"):
        out = self.ok("wave")
        self.assertIn(f"TASK {task} kind=behavior", out)
        self.assertIn("AGENT spec-implementer", out)
        text = (self.work / f"extracts/task-{task}.md").read_text()
        self.ok("green", task)
        self.assertIn("TASK 5 kind=verify-app", self.ok("wave"))
        return text

    def test_the_brief_names_the_skill_only_from_the_design_on(self):
        (self.repo / f"{self.SKILL}/features/README.md").unlink()  # a person can write the skill in another form
        self.intake()
        self.ok("next", "--take")
        self.assertNotIn("VERIFY", self.brief)
        self.artifact("requirements")
        self.ok("gate")
        self.ok("approve", "--quote", "yes")
        self.ok("next")
        self.assertIn(f"\nVERIFY {self.SKILL}/SKILL.md\n", self.brief)
        self.artifact("design")
        self.assertIn("App V2 (verify-lending): renew loan 1 a second time at the desk → ", self.ok("gate"))
        self.ok("approve", "--quote", "yes")
        self.ok("next")
        self.assertIn(f"VERIFY {self.SKILL}/SKILL.md", self.brief)

    def test_a_design_with_no_app_case_closes_the_gate(self):
        self.intake()
        self.phase("requirements")
        self.ok("next")
        shutil.copy(SPECS / "good-feature/design.md", self.dir / "design.md")
        self.assertIn("VERIFY_MISSING", self.stops(1, "gate"))

    def test_the_gate_shows_a_criterion_that_only_the_app_proves(self):
        self.intake()
        self.phase("requirements")
        self.ok("next")
        shutil.copy(SPECS / "good-design-first/design.md", self.dir / "design.md")
        self.assertNotIn("Only an app flow proves", self.ok("gate"))
        self.ok("reject", "--note", "Prove the refusal in the app")
        self.ok("next")
        p = self.dir / "design.md"
        p.write_text(re.sub(r"- \*\*TC-2\*\*.*\n", "", p.read_text()))
        self.assertIn("  Only an app flow proves: 1.2\n", self.ok("gate"))

    def test_the_app_runs_after_the_full_suite(self):
        folder = self.to_verify()
        self.assertLess(self.last_out.index("GREEN 4"), self.last_out.index("TASK 5 kind=verify-app"))
        self.assertIn("AGENT spec-e2e", self.last_out)
        text = (self.work / "extracts/task-5.md").read_text()
        for part in (
            f"verified {self.name} 5`",
            f"`EVIDENCE`: `{folder}`",
            f"`SKILL`: `{self.SKILL}/SKILL.md`",
            "| V1 | verify-lending | renew loan 1",
        ):
            self.assertIn(part, text)
        for part in ("`GREEN`", "Full test commands"):
            self.assertNotIn(part, text)
        self.assertIn("has no command", self.stops(2, "green", "5"))
        self.report()
        self.assertIn("VERIFIED 5 cases=2", self.ok("verified", "5"))
        out = self.ok("wave")
        self.assertIn("WAVE 3 OK files=0 commands=0", out)
        self.assertIn("ALL TASKS DONE", out)
        self.assertIn(f"EVIDENCE {folder}/report.json", (self.work / "brief-review-spec.md").read_text())
        self.assertNotIn("EVIDENCE", (self.work / "brief-review-standards.md").read_text())
        self.review(1)
        out = self.ok("gate")
        self.assertIn("FULL SUITE exit=0", out)
        self.assertIn(
            f"- V1 pass: the screen of V1. Evidence: `{folder}/V1.txt`", (self.dir / "reviews/review-1.md").read_text()
        )

    def test_a_report_with_no_proof_does_not_count(self):
        folder = self.to_verify()
        self.assertIn("MISSING", self.stops(1, "verified", "5"))
        self.report()
        path = self.repo / folder / "report.json"
        good = json.loads(path.read_text())
        self.put("old.txt", "x")
        for change, message in (
            ({"evidence": []}, "V1 has no evidence"),
            ({"evidence": ["gone.png"]}, "gone.png is not a file"),
            ({"evidence": [str(self.repo / "old.txt")]}, "old.txt is not a file"),
            ({"evidence": ["report.json"]}, "report.json is not a file"),
            ({"id": "V2"}, "V1 has no results"),
            ({"id": "V9"}, "V9 is not a case"),
            ({"saw": " "}, "must be"),
            ({"result": "ok"}, "must be"),
        ):
            with self.subTest(message):
                path.write_text(json.dumps({"cases": [good["cases"][0] | change, good["cases"][1]]}))
                self.assertIn(message, self.stops(1, "verified", "5"))
        path.write_text(json.dumps(good))
        self.assertIn(
            "UNDECLARED old.txt", self.stops(1, "verified", "5")
        )  # the app must not leave files in the repository
        (self.repo / "old.txt").unlink()
        self.assertEqual(self.state["tasks"]["5"]["attempts"], 0)
        self.ok("verified", "5")

    def test_a_failed_case_opens_its_task_and_runs_again(self):
        first = self.to_verify()
        self.report(V1="fail")
        out = self.stops(1, "verified", "5")
        self.assertIn("VERIFY FAILED 5 attempt 1 of 3", out)
        self.assertIn("REWORK task 1", out)  # V1 covers 1.1, and task 1 owns 1.1
        self.assertEqual(
            [self.state["tasks"][t]["status"] for t in "12345"], ["pending", "done", "done", "pending", "pending"]
        )
        text = self.rework("1")
        for part in ("The running app failed", "Saw: the screen of V1", "Expected: the report shows the due date"):
            self.assertIn(part, text)
        second = self.state["tasks"]["5"]["evidence"]
        self.assertNotEqual(first, second)
        self.report()
        self.ok("verified", "5")
        self.assertIn("ALL TASKS DONE", self.ok("wave"))

    def test_wave_records_a_report_that_the_agent_did_not_record(self):
        first = self.to_verify()
        self.assertIn("TASK 5 kind=verify-app", self.ok("wave"))  # no report yet
        path = self.repo / self.report() / "report.json"
        good = path.read_text()
        path.write_text(json.dumps({"cases": json.loads(good)["cases"][:1]}))
        out = self.ok("wave")
        self.assertIn("V2 has no results", out)
        self.assertIn("TASK 5 kind=verify-app", out)
        self.assertEqual(self.state["tasks"]["5"]["attempts"], 0)
        self.report(V2="fail")
        self.put("old.txt", "x")
        self.assertIn("UNDECLARED old.txt", self.stops(1, "wave"))
        (self.repo / "old.txt").unlink()
        out = self.ok("wave")
        self.assertIn("VERIFY FAILED 5 attempt 1 of 3", out)
        self.assertNotIn("Stop and report", out)
        self.assertIn("TASK 3 kind=behavior", out)
        self.assertIn("Saw: the screen of V2", (self.work / "extracts/task-3.md").read_text())
        self.ok("green", "3")
        self.assertIn("TASK 5 kind=verify-app", self.ok("wave"))
        self.assertNotEqual(first, self.state["tasks"]["5"]["evidence"])
        self.assertIn('"fail"', path.read_text())  # the evidence of the failed run stays
        self.report(V1="blocked", V2="blocked")
        self.assertIn("BLOCKED task 5", self.stops(5, "wave"))
        self.ok("unblock", "5", "--note", "The app starts now.")
        self.report()
        out = self.ok("wave")
        self.assertIn("VERIFIED 5 cases=2", out)
        self.assertIn("ALL TASKS DONE", out)

    def test_the_third_failure_stops_for_the_user(self):
        self.to_verify()
        for n in (1, 2):
            self.report(V2="fail")
            self.assertIn(f"attempt {n} of 3", self.stops(1, "verified", "5"))
            self.rework()
        self.report(V2="fail")
        self.assertIn("BLOCKED task 3", self.stops(5, "verified", "5"))
        self.assertIn("BLOCKED task 3", self.stops(5, "wave"))
        self.assertIn("Start spec-implementer", self.ok("unblock", "3", "--note", "Show the error in red."))
        text = self.rework()
        self.assertIn("The running app failed", text)
        self.assertIn("The user said: Show the error in red.", text)
        self.report()
        self.ok("verified", "5")

    def test_an_app_that_does_not_start_stops_for_the_user(self):
        first = self.to_verify()
        self.report(V1="blocked", V2="blocked")
        self.assertIn("BLOCKED task 5", self.stops(5, "verified", "5"))
        self.assertIn("Start spec-e2e", self.ok("unblock", "5", "--note", "The simulator runs now."))
        self.assertIn("TASK 5 kind=verify-app", self.ok("wave"))
        self.assertNotEqual(first, self.state["tasks"]["5"]["evidence"])
        self.assertIn("The simulator runs now.", (self.work / "extracts/task-5.md").read_text())
        self.report()
        self.ok("verified", "5")

    def test_a_review_fix_verifies_the_app_again(self):
        self.to_verify()
        self.report()
        self.ok("verified", "5")
        self.ok("wave")
        self.review(1, spec=[ReviewFlow.P3 | {"task": "5", "where": "src/lending/loans.py:5"}])
        self.ok("gate")
        self.assertIn("REWORK task", self.ok("decide", "--fix", "P3-1", "--quote", "fix it"))
        self.assertEqual([self.state["tasks"][t]["status"] for t in "45"], ["pending", "pending"])
        self.rework("1")
        self.report()
        self.ok("verified", "5")
        self.assertIn("FIXED review 1", self.ok("wave"))

    def test_a_skill_that_comes_later_needs_its_flows_before_the_review(self):
        late = ".claude/skills/verify-web/SKILL.md"
        self.to_verify()
        self.put(late, "x\n")
        self.report()
        self.ok("allow", "5", late, "the user made it")
        self.ok("verified", "5")
        out = self.ok("wave")
        self.assertIn(f"NEW SKILL {late} came after the design", out)
        self.assertEqual(self.state["phase"], "execute")
        self.change("design", "### App Verification\n", "### App Verification\n\nverify-web: no page changes.\n")
        self.ok("sync", "--take")
        self.ok("next")
        self.assertIn(late, self.brief)
        self.ok("gate")
        self.ok("approve", "--quote", "yes")
        self.assertEqual(spec.late_skills(spec.Store(self.repo, self.name), self.state), [])

    def test_only_the_words_of_the_user_skip_the_app(self):
        self.to_verify()
        self.report(V1="blocked")
        self.stops(5, "verified", "5")
        self.stops(2, "skip-app", "--quote", " ")
        self.ok("skip-app", "--quote", "no, do not run the app")
        self.assertIn("ALL TASKS DONE", self.ok("wave"))
        self.assertIn("NOT_VERIFIED", (self.work / "brief-review-spec.md").read_text())
        self.review(1)
        self.assertIn("Not verified in the app. Report:", self.ok("gate"))
        text = (self.dir / "reviews/review-1.md").read_text()
        self.assertIn('Not verified in the app. The user said: "no, do not run the app"', text)
        self.assertIn("- [ ] 5.1", (self.dir / "tasks.md").read_text())

    def test_sync_of_a_complete_spec_finds_the_skill_again(self):
        self.to_verify()
        self.report()
        self.ok("verified", "5")
        self.ok("wave")
        self.review(1)
        self.ok("gate")
        self.ok("approve", "--quote", "finish")
        self.assertFalse(self.work.exists())
        subprocess.run(["git", "add", "-A"], cwd=self.repo, check=True)
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], cwd=self.repo, check=True
        )
        self.change("tasks", "the due date is 14 days later.", "the due date is 14 days after the old one.")
        self.assertIn("STALE tasks\nNEXT sync", self.ok("sync"))
        self.assertEqual(self.state["verify_skills"], [f"{self.SKILL}/SKILL.md"])
        self.assertEqual(self.state["test_commands"], [SUITE])
        self.ok("next")
        self.ok("gate")


class ResumeTests(Flow):
    def test_next_is_the_same_from_disk(self):
        self.intake()
        out = self.ok("next", "--take")
        self.assertIn("PHASE requirements", out)
        self.assertIn("phases/write.md", out)
        self.assertIn("templates/rules.md", self.brief)
        self.assertLess(len(out), 500)
        self.assertTrue(Path(re.findall(r"READ (\S+)", out)[0]).is_file())

    def test_lease_stops_a_second_run(self):
        self.intake()
        out = self.ok("next", "--take")
        run = re.findall(r"RUN (r\d+)", out)[0]
        self.assertIn("holds this spec", self.stops(3, "next"))
        self.ok("next", "--run", run)
        self.assertNotIn(f"RUN {run} ", self.ok("next", "--take"))

    def test_gate_frees_the_lease(self):
        self.intake()
        self.ok("next", "--take")
        self.artifact("requirements")
        self.ok("gate")
        self.assertIn("gate is open", self.ok("next"))


class ExecuteTests(Flow):
    def test_full_run(self):
        self.run_cmd = self.cli  # one run from the start to DONE uses the real command line
        self.to_execute()
        self.all_waves()
        self.assertIn("reports/review-1-spec.json", (self.work / "brief-review-spec.md").read_text())
        open_steps = [l for l in (self.dir / "tasks.md").read_text().splitlines() if "[ ]" in l]
        self.assertEqual(open_steps, ["- [ ] 1.3* Write property tests (P1)"])  # the user chose none
        self.stops(1, "gate")
        self.review(1)
        self.assertIn("TASKS 4/4 FULL SUITE exit=0", self.ok("gate"))
        self.assertIn("DONE", self.ok("approve", "--quote", "ship it"))
        self.assertEqual(
            sorted(p.name for p in self.dir.iterdir()), ["design.md", "requirements.md", "reviews", "tasks.md"]
        )
        self.assertEqual([p.name for p in (self.dir / "reviews").iterdir()], ["review-1.md"])
        self.assertEqual((self.repo / ".specs/.gitignore").read_text(), "*/.flow/\n")
        self.assertIn("There is no open spec", self.run_cmd("status")[1])
        # a later change: the committed spec is the approved one
        git = lambda *c: subprocess.run(["git", *c], cwd=self.repo, check=True, capture_output=True)
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "spec")
        self.assertIn("IN SYNC", self.ok("sync"))
        self.change(
            "requirements", "1. WHEN a member renews an active loan on", "1. WHEN a member renews one active loan on"
        )
        out = self.ok("sync")
        self.assertIn("STALE requirements design tasks", out)
        self.assertEqual(self.state["test_commands"], [SUITE])
        self.assertEqual(self.state["optional"], {"property": False, "e2e": False, "quote": "the committed spec"})
        self.ok("next")
        self.assertIn("UNCHANGED design, tasks", self.ok("gate"))
        self.ok("approve", "--quote", "yes")
        self.assertEqual(
            {t: v["status"] for t, v in self.state["tasks"].items()},
            {"1": "pending", "2": "done", "3": "done", "4": "pending"},
        )

    def test_extract_has_only_the_parts_of_the_task(self):
        self.to_execute()
        self.ok("wave")
        text = (self.work / "extracts/task-1.md").read_text()
        for part in (
            "1.1 WHEN a member renews",
            "TC-1",
            "Library.renew",
            SUITE,
            "through `Library` (small)",
            "a loan from 2026-03-01",
        ):
            self.assertIn(part, text)
        for part in ("### Files", "### Call Tree", "### Implementation"):  # the task names the flow
            self.assertIn(part, text)
        for part in ("TC-2", "1.2 IF", "Alternatives Considered", "Property 1", "### Test Cases"):
            self.assertNotIn(part, text)
        self.assertLess(len(text), 6000)
        self.assertIn("leaves out the optional step 1.3", text)

    def test_extract_has_the_setup_and_the_readers_of_each_flow(self):
        """The data that the cases of a flow share, and its screen. Each flow can have a Blast Radius."""
        self.to_execute()
        p = self.dir / "design.md"
        text = p.read_text().replace("### Files\n", "### User Interface\n\nThe button.\n\n### Files\n")
        more = "## Return a loan\n\n### Blast Radius\n\nThe day report.\n\n---\n\n## Correctness Properties"
        p.write_text(text.replace("## Correctness Properties", more))
        self.ok("extract", "1")
        text = (self.work / "extracts/task-1.md").read_text()
        for part in ("a loan from 2026-03-01", "### Call Tree", "The button."):
            self.assertEqual(text.count(part), 1, part)
        self.ok("extract", "2")  # it names "Blast Radius"
        text = (self.work / "extracts/task-2.md").read_text()
        for part in ("the fee of a loan that has no renewal", "The day report."):
            self.assertEqual(text.count(part), 1, part)

    def test_optional_steps_run_only_when_selected(self):
        self.intake()
        for kind in ("requirements", "design"):
            self.phase(kind)
        self.ok("next")
        self.artifact("tasks")
        out = self.ok("gate")
        self.assertIn("Optional steps: 1.3 Write property tests (P1)", out)
        self.assertIn("OPTIONAL no answer yet. Ask the user to choose: property, none.", out)
        self.assertIn("optional tests have no answer", self.stops(2, "approve", "--quote", "approved"))
        self.assertIn("these choices: property, none", self.stops(2, "optional", "e2e", "--quote", "x"))
        self.assertIn("OPTIONAL property", self.ok("optional", "property", "--quote", "yes, the property tests"))
        self.assertIn("OPTIONAL property. Ask", self.ok("gate"))
        self.ok("approve", "--quote", "approved")
        self.ok("next")
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))
        self.ok("green", "3")
        self.assertIn("TASK 1 kind=behavior", self.ok("wave"))
        text = (self.work / "extracts/task-1.md").read_text()
        self.assertIn("Property 1", text)
        self.assertIn("1.3* Write property tests", text)
        self.assertIn("only the optional property tests", text)
        self.assertNotIn("1.2 Add the smallest", text)
        self.assertIn("needs no red", self.stops(2, "red", "1"))
        self.ok("green", "1")
        self.assertIn("- [x] 1.3* Write property tests", (self.dir / "tasks.md").read_text())
        self.assertIn("ALL TASKS DONE", self.ok("wave"))

    def test_green_needs_red(self):
        self.to_execute()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW)
        self.code(RENEW)
        self.assertIn("no red result", self.stops(2, "green", "1"))
        self.assertIn("passes before the change", self.stops(1, "red", "1"))

    def test_red_needs_its_test_file_and_a_command_that_runs(self):
        self.to_execute()
        self.ok("wave")
        self.assertIn("None of the declared test files", self.stops(1, "red", "1"))
        self.assertIn("needs no red", self.stops(2, "red", "2"))
        self.put("tests/test_renew.py", TEST_RENEW)
        with mock.patch.object(spec, "run_command", lambda *_: (127, self.work / "request.md")):
            self.assertIn("did not run (exit 127)", self.stops(1, "red", "1"))

    def test_a_timeout_is_not_an_attempt(self):
        self.to_execute()
        self.stops(2, "set", "time_limit", "0")
        self.ok("set", "time_limit", "40")
        self.assertEqual(self.state["time_limit"], 40)
        self.first_wave()
        self.ok("wave")
        state = self.state | {"time_limit": 0.0001}
        (self.work / "state.json").write_text(json.dumps(state))
        out = self.stops(1, "green", "2")
        for part in ("TIMEOUT", "does not count", "time_limit <minutes>"):
            self.assertIn(part, out)
        self.assertEqual(self.state["tasks"]["2"]["attempts"], 0)

    def test_the_reviewer_gets_each_test_that_changed_after_red(self):
        self.to_execute()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW)
        self.put("tests/test_fee_guard.py", TEST_GUARD)
        self.ok("red", "1")
        self.put("tests/test_renew.py", TEST_RENEW + "\n")
        self.code(RENEW)
        self.assertIn("\nOK\n", self.ok("green", "1"))  # the last lines have the number of tests
        self.assertEqual(self.state["tasks"]["1"]["tests_after_red"], ["tests/test_renew.py"])
        self.assertEqual(spec.changed_tests(self.state), [("1", "tests/test_renew.py")])

    def test_task_of_a_later_wave_cannot_run(self):
        self.to_execute()
        self.ok("wave")
        self.stops(2, "red", "3")

    def test_three_failures_block_the_task(self):
        self.to_execute()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW)
        self.ok("red", "1")
        self.stops(1, "green", "1")
        self.stops(1, "green", "1")
        self.assertIn("BLOCKED", self.stops(5, "green", "1"))
        self.stops(5, "wave")
        self.assertIn("BLOCKED task 1", self.ok("next", "--take"))
        self.ok("unblock", "1", "--note", "Use timedelta.")
        self.assertIn("Use timedelta.", (self.work / "extracts/task-1.md").read_text())
        self.code(RENEW)
        self.ok("green", "1")

    def test_undeclared_file_and_regression(self):
        self.to_execute()
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        good = p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += ")
        p.write_text(good)
        self.ok("green", "3")
        self.put("src/lending/extra.py", "X = 1\n")
        self.assertIn("UNDECLARED src/lending/extra.py", self.stops(1, "wave-check"))
        self.ok("allow", "3", "src/lending/extra.py", "shared constant")
        p.write_text(good.replace('Decimal("0.25")', 'Decimal("0.30")'))
        out = self.stops(1, "wave-check")
        self.assertIn("REGRESSION task 2", out)
        self.assertIn(
            "SUSPECT TASK 3 kind=behavior EXTRACT .specs/loan-renewal/.flow/extracts/task-3.md AGENT spec-implementer (changed src/lending/extra.py; changed src/lending/loans.py; changed tests/test_renew.py)",
            out,
        )
        p.write_text(good.replace('Decimal("0.25")', 'Decimal("0.25") + undefined_name'))
        out = self.stops(1, "wave-check")  # the traceback names loans.py
        self.assertIn("(src/lending/loans.py is in the log)", out)
        p.write_text(good)
        self.ok("wave-check")

    def test_a_command_runs_one_time_on_the_same_code(self):
        self.to_execute()
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        good = p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += ")
        p.write_text(good)
        self.ok("green", "3")
        self.put("src/lending/extra.py", "X = 1\n")
        self.stops(1, "wave-check")
        ran = len(list((self.work / "logs").glob("wave-*.log")))
        self.ok("allow", "3", "src/lending/extra.py", "shared constant")
        self.assertRegex(self.ok("wave-check"), r"commands=0 already_passed=[1-9]")  # allow changes no code
        self.assertEqual(len(list((self.work / "logs").glob("wave-*.log"))), ran)
        p.write_text(good.replace('Decimal("0.25")', 'Decimal("0.30")'))
        self.assertIn("REGRESSION task 2", self.stops(1, "wave-check"))
        self.assertIn("REGRESSION task 2", self.stops(1, "wave-check"))  # a failed command always runs again

    def test_a_failed_final_task_stops_the_wave(self):
        self.to_execute()
        self.first_wave()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))
        self.ok("green", "3")
        p = self.repo / "src/lending/report.py"
        good = p.read_text()
        self.ok("allow", "3", "src/lending/report.py", "test")
        p.write_text(good.replace("l.returned == day", "False"))
        self.assertIn("NOT GREEN 4", self.stops(1, "wave"))
        p.write_text(good)
        self.assertIn("ALL TASKS DONE", self.ok("wave"))

    def test_parallel_results_are_not_lost(self):
        self.to_execute()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW)
        self.put("tests/test_fee_guard.py", TEST_GUARD)
        self.run_cmd = self.cli  # two processes share state.json
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda a: self.ok(*a), [("red", "1"), ("green", "2")]))
        self.assertEqual([self.state["tasks"][t]["status"] for t in "12"], ["red", "done"])

    def test_test_output_is_short(self):
        self.to_execute()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW + "    def test_noise(self):\n        print('noise\\n' * 500)\n")
        out = self.ok("red", "1")
        self.assertLess(len(out.splitlines()), 26)


class ChainTests(Flow):
    """Task 3 changes the files of task 1 in the next wave, so one implementer does both."""

    waves = '{ "id": 0, "tasks": ["1"] },\n    { "id": 1, "tasks": ["3"] },\n    { "id": 2, "tasks": ["2"] },\n    { "id": 3, "tasks": ["4"] }'
    extra_file = None

    def artifact(self, kind):
        super().artifact(kind)
        if kind == "tasks" and self.waves:
            p = self.dir / "tasks.md"
            text = re.sub(r'\{ "id": 0.*?"tasks": \["4"\] \}', self.waves, p.read_text(), flags=re.DOTALL)
            if self.extra_file:
                text = text.replace(
                    '"design": ["Library.renew"],\n      "files": ["src/lending/loans.py"',
                    f'"design": ["Library.renew"],\n      "files": ["{self.extra_file}", "src/lending/loans.py"',
                )
            p.write_text(text)

    def limit(self):
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))

    def test_one_line_starts_the_chain_with_the_first_extract_only(self):
        self.to_execute()
        out = self.ok("wave")
        self.assertIn(
            "CHAIN 1 3 kind=behavior EXTRACT .specs/loan-renewal/.flow/extracts/task-1.md AGENT spec-implementer", out
        )
        self.assertNotIn("TASK 1", out)
        self.assertFalse((self.work / "extracts/task-3.md").exists())
        self.put("tests/test_renew.py", TEST_RENEW)
        self.ok("red", "1")
        self.code(RENEW)
        out = self.ok("green", "1")
        self.assertIn("NEXT 3 kind=behavior EXTRACT .specs/loan-renewal/.flow/extracts/task-3.md", out)
        self.assertTrue((self.work / "extracts/task-3.md").exists())
        self.limit()
        self.assertIn("CHAIN DONE", self.ok("green", "3"))
        out = self.ok("wave")
        self.assertIn("WAVE 0 OK", out)
        self.assertIn("WAVE 2\nTASK 2 kind=guard", out)  # task 3 is done, so wave 1 is empty

    def test_no_next_extract_before_green(self):
        self.to_execute()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW)
        self.ok("red", "1")
        out = self.stops(1, "green", "1")
        self.assertIn("NOT GREEN 1", out)
        self.assertNotIn("NEXT", out)
        self.assertFalse((self.work / "extracts/task-3.md").exists())

    def test_a_stopped_chain_starts_again_at_its_first_open_task(self):
        self.to_execute()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW)
        self.ok("red", "1")
        self.code(RENEW)
        self.ok("green", "1")
        out = self.ok("wave")  # the implementer stopped after task 1
        self.assertIn("CHAIN 3 kind=behavior EXTRACT .specs/loan-renewal/.flow/extracts/task-3.md", out)
        self.assertNotIn("TASK 1", out)


class ChainFileTests(ChainTests):
    extra_file = "src/lending/limit.py"

    def test_a_file_of_a_later_task_is_undeclared(self):
        self.to_execute()
        self.ok("wave")
        self.put("tests/test_renew.py", TEST_RENEW)
        self.ok("red", "1")
        self.code(RENEW)
        self.put("src/lending/limit.py", "LIMIT = 1\n")
        out = self.stops(1, "green", "1")
        self.assertIn("UNDECLARED src/lending/limit.py: a file of another task of the chain", out)
        (self.repo / "src/lending/limit.py").unlink()
        self.assertIn("NEXT 3", self.ok("green", "1"))
        self.put("src/lending/limit.py", "LIMIT = 1\n")
        self.limit()
        self.assertIn("CHAIN DONE", self.ok("green", "3"))  # task 3 declares the file

    test_one_line_starts_the_chain_with_the_first_extract_only = None
    test_no_next_extract_before_green = None
    test_a_stopped_chain_starts_again_at_its_first_open_task = None


class NoChainTests(ChainTests):
    waves = None  # tasks 1 and 2 run in wave 0. Task 2 is in tests/, and task 3 also changes tests/

    def test_no_chain_when_a_task_of_the_wave_shares_a_top_folder(self):
        self.to_execute()
        out = self.ok("wave")
        self.assertNotIn("CHAIN", out)
        self.assertIn("TASK 1 kind=behavior", out)
        self.assertIn("TASK 2 kind=guard", out)

    test_one_line_starts_the_chain_with_the_first_extract_only = None
    test_no_next_extract_before_green = None
    test_a_stopped_chain_starts_again_at_its_first_open_task = None


class SerialTests(Flow):
    """In serial mode, one implementer does up to 5 tasks in wave order."""

    def to_tasks_gate(self):
        self.intake()
        for kind in ("requirements", "design"):
            self.phase(kind)
        self.ok("next")
        self.artifact("tasks")
        out = self.ok("gate")
        self.no_optional()
        return out

    def test_the_tasks_gate_asks_for_the_mode_and_parallel_is_the_default(self):
        out = self.to_tasks_gate()
        self.assertIn("MODE parallel. Ask the user to choose one: single (lowest cost, slowest", out)
        self.assertIn("| serial (medium cost, medium speed", out)
        self.assertIn("| parallel (highest cost, fastest", out)
        self.ok("approve", "--quote", "approved")
        self.ok("next")
        out = self.ok("wave")
        self.assertIn("TASK 1 kind=behavior", out)
        self.assertIn("TASK 2 kind=guard", out)

    def test_the_mode_needs_the_tasks_phase_or_later(self):
        self.ok("new", "--workflow", self.workflow, "--request", "renew a loan")
        self.assertIn("Choose the mode at the gate", self.stops(2, "mode", "serial", "--quote", "serial"))

    def test_one_implementer_does_the_tasks_in_wave_order(self):
        self.to_tasks_gate()
        self.assertIn("MODE serial", self.ok("mode", "serial", "--quote", "approved, one at a time"))
        self.ok("approve", "--quote", "approved, one at a time")
        self.ok("next")
        out = self.ok("wave")
        self.assertIn(
            "WAVE 0-1\nCHAIN 1 2 3 kind=behavior EXTRACT .specs/loan-renewal/.flow/extracts/task-1.md AGENT spec-implementer",
            out,
        )
        self.assertNotIn("TASK", out)
        self.put("tests/test_renew.py", TEST_RENEW)
        self.ok("red", "1")
        self.code(RENEW)
        self.assertIn("NEXT 2 kind=guard EXTRACT", self.ok("green", "1"))
        self.assertIn("Kind: guard", (self.work / "extracts/task-2.md").read_text())
        self.put("tests/test_fee_guard.py", TEST_GUARD)
        self.assertIn("NEXT 3 kind=behavior", self.ok("green", "2"))
        self.put("tests/test_renew.py", TEST_RENEW + TEST_LIMIT)
        self.ok("red", "3")
        p = self.repo / "src/lending/loans.py"
        p.write_text(p.read_text().replace("        loan.due += ", LIMIT + "        loan.due += "))
        self.assertIn("CHAIN DONE", self.ok("green", "3"))
        out = self.ok("wave")
        self.assertIn("WAVE 0-1 OK", out)
        for part in ("GREEN 4", "ALL TASKS DONE"):
            self.assertIn(part, out)


class BatchTests(unittest.TestCase):
    """Serial mode takes up to 5 tasks for one implementer. Single mode takes all, up to the e2e or final task."""

    def test_the_batch_limit_of_each_mode(self):
        self.assertEqual(
            spec.serial_batch(
                {"tasks": {"1": {"kind": "behavior"}, "2": {"kind": "verify-app"}}}, [(0, ["1"]), (1, ["2"])], None
            ),
            ["1"],
        )
        kinds = {str(i): "behavior" for i in range(1, 8)} | {"8": "e2e", "9": "final"}
        state = {"tasks": {t: {"kind": k} for t, k in kinds.items()}}
        todo = [(0, ["1", "2"]), (1, ["3", "4", "5"]), (2, ["6", "7"]), (3, ["8"]), (4, ["9"])]
        self.assertEqual(spec.serial_batch(state, todo, spec.BATCH["serial"]), ["1", "2", "3", "4", "5"])
        self.assertEqual(spec.serial_batch(state, todo, spec.BATCH["single"]), ["1", "2", "3", "4", "5", "6", "7"])


class Checks(Flow):
    """The missing tools of an existing project, and the lint, format and type commands of the final task."""

    QA = "Q: Ruff for Python?\nA: format only"
    LINT = "python3 tools/lint.py"
    extra = ""

    def code(self, body):
        super().code(body + self.extra)

    def setUp(self):
        super().setUp()
        (self.repo / ".specs/offers.json").unlink()

    def test_the_user_answers_each_offer_one_time(self):
        self.ok("new", "--workflow", "requirements-first", "--request", "x")
        self.ok("explore", "behavior")
        brief = (self.work / "briefs/explore-behavior.md").read_text()
        self.assertIn("FIND the lint, format and type commands\n", brief)
        self.note(TESTS + "**Tools:** lint `make lint`\n**Missing:** `Python format`, `Python types`\n")
        out = self.ok("offer")
        for part in ("OFFER standards: spec-steering", "OFFER verify: spec-setup", "OFFER Python types has no tool"):
            self.assertIn(part, out)
        out = self.stops(2, "agree", INTENT, "--quote", "yes")
        self.assertIn("no answer for: standards, verify, Python format, Python types", out)
        self.assertTrue(Path(re.findall(r"READ (\S+)", out)[0]).is_file())
        self.stops(2, "offer", "yes", "--yes", "standards")  # the question is absent
        self.assertIn("two answers", self.stops(2, "offer", self.QA, "--yes", "verify", "--no", "verify"))
        self.assertIn("is not an offer", self.stops(2, "offer", self.QA, "--no", "Rust lint"))
        self.assertIn("'<language> lint=<tool>'", self.stops(2, "offer", self.QA, "--add", "Python format"))
        self.ok(
            "offer",
            self.QA,
            "--add",
            "Python format=Ruff",
            "--no",
            "Python types",
            "--no",
            "verify",
            "--yes",
            "standards",
        )
        out = self.ok("offer")  # nothing waits for this offer, because the agent decides if it applies
        self.assertRegex(out, r"\AOFFER scans: .+\nDEVSECOPS .+/devsecops/SKILL\.md\n\Z")
        self.ok("offer", self.QA, "--no", "scans")
        self.assertEqual(self.ok("offer").strip(), "NO OFFER")
        self.assertEqual(self.state["checks"], {"want": ["lint", "format"], "add": ["Python format=Ruff"]})
        self.assertIn("A: format only", (self.work / "interview.md").read_text())
        self.agree()  # the interview goes on, and only the design waits
        self.phase("requirements")
        self.ok("next", "--take")
        out = self.ok("approach", "--none", "one way")
        self.assertIn("phases/companions.md", out)
        self.assertIn("COMMAND /sdd:spec-steering new\n", out)
        self.assertNotIn("BRIEF", out)
        self.put(".claude/skills/coding-standards/SKILL.md", "x\n")
        self.assertIn("phases/write.md", self.ok("next"))
        self.assertIn("CHECKS lint `make lint`\nCHECKS_ADD Python format=Ruff\nCHECKS_GUIDE ", self.brief)
        self.assertTrue(Path(re.findall(r"(?m)^CHECKS_GUIDE (.+)$", self.brief)[0]).is_file())
        # the next spec asks nothing again
        shutil.rmtree(self.dir)
        self.ok("new", "--workflow", "requirements-first", "--request", "x")
        self.ok("explore", "behavior")
        self.assertIn("NO python types\n", (self.work / "briefs/explore-behavior.md").read_text())
        self.note(TESTS + "**Tools:** none\n**Missing:** `Python Types`, `Python types`\n")
        self.assertEqual(self.ok("offer").strip(), "NO OFFER")

    def test_a_yes_to_the_scans_holds_for_the_repository(self):
        self.put(".specs/offers.json", json.dumps({n: {"answer": "no"} for n in ("standards", "verify")}))
        self.ok("new", "--workflow", "requirements-first", "--request", "x")
        self.ok("explore", "behavior")
        self.note(TESTS + "**Tools:** lint `make lint`\n")
        with mock.patch.dict(spec.ROUTES, {"DEVSECOPS": self.repo / "none/SKILL.md"}):  # the skill is not installed
            self.assertNotIn("DEVSECOPS", self.ok("offer"))
        self.ok("research", "scans")  # before the agreement, as for a missing tool
        self.ok("offer", self.QA, "--yes", "scans")
        self.assertEqual(json.loads((self.repo / ".specs/offers.json").read_text())["scans"]["answer"], "yes")
        self.assertEqual(self.ok("offer").strip(), "NO OFFER")
        self.agree()

    def test_a_gap_that_a_later_explorer_finds_gets_its_offer(self):
        self.put(".specs/offers.json", json.dumps({n: {"answer": "no"} for n in ("standards", "verify")}))
        self.ok("new", "--workflow", "design-first", "--request", "x")
        self.agree()
        self.note(TESTS + "**Tools:** none\n**Missing:** `Go lint`\n", "architecture")
        self.assertIn("no answer for: Go lint", self.stops(2, "approach", "--none", "one way"))
        self.assertIn(
            "NEED Go lint", [self.ok("research", "Go lint"), (self.work / "briefs/options.md").read_text()][1]
        )
        self.ok("offer", self.QA, "--no", "Go lint")
        self.ok("approach", "--none", "one way")

    def test_the_record_of_the_design_approach_is_offered_one_time(self):
        self.put(".specs/offers.json", json.dumps({n: {"answer": "no"} for n in ("standards", "verify")}))
        self.intake()
        self.phase("requirements")
        self.ok("next")
        self.artifact("design")
        self.ok("gate")
        self.assertIn("OFFER design-approach", self.ok("approve", "--quote", "yes"))
        self.ok("offer", self.QA, "--no", "design-approach")
        self.change("design", "counts the renewal", "marks the renewal")
        self.ok("sync", "--take")
        self.ok("next")
        self.ok("gate")
        out = self.ok("approve", "--quote", "yes")
        self.assertIn("ADR Ask", out)
        self.assertNotIn("OFFER", out)

    def test_nobody_looked_for_the_tools(self):
        self.put(".specs/offers.json", json.dumps({n: {"answer": "no"} for n in ("standards", "verify")}))
        self.intake()
        self.assertIn("TOOLS nobody recorded them", self.phase("requirements"))

    def to_final(self, old="", loans=""):
        """A plan that has a lint command. The command reports each line with the word BAD."""
        self.put(
            "tools/lint.py",
            "import pathlib, sys\nbad = [f'{p}:{n}: BAD' for p in sorted(pathlib.Path('src').rglob('*.py'))\n"
            "       for n, l in enumerate(p.read_text().splitlines(), 1) if 'BAD' in l]\nprint(*bad, sep='\\n')\nsys.exit(bool(bad))\n",
        )
        if old:
            report = self.repo / "src/lending/report.py"
            report.write_text(report.read_text() + old)
        git = ("git", "-c", "user.name=t", "-c", "user.email=t@example.com")
        for args in (("add", "-A"), ("commit", "-q", "-m", "tools")):
            subprocess.run([*git, *args], cwd=self.repo, check=True, capture_output=True)
        self.ok("new", "--workflow", "requirements-first", "--request", "x")
        self.note(TESTS + "**Tools:** none\n**Missing:** `Python lint`\n")
        self.ok("offer", self.QA, "--add", "Python lint=Ruff", "--no", "standards", "--no", "verify")
        self.agree()
        self.ok("approach", "--none", "one way")
        self.phase("requirements")
        self.phase("design")
        self.ok("next")
        self.artifact("tasks")
        self.assertIn("no lint command", self.stops(1, "gate"))
        self.change("tasks", '"kind": "final",', f'"kind": "final",\n      "checks": {{"lint": ["{self.LINT}"]}},')
        self.ok("gate")
        self.no_optional()
        self.ok("approve", "--quote", "yes")
        self.extra = loans

    def test_an_old_finding_does_not_stop_the_final_task(self):
        self.to_final(old="# BAD\n")
        self.all_waves()
        self.assertEqual(self.state["checks"]["first"][self.LINT]["files"], ["src/lending/report.py"])
        self.assertEqual(self.state["phase"], "review")

    def test_a_finding_of_this_spec_stops_the_final_task(self):
        self.to_final(old="# BAD\n", loans="# BAD\n")
        with self.assertRaises(AssertionError) as e:
            self.all_waves()
        text = str(e.exception)
        self.assertIn("the full suite passes, but a check does not", text)
        self.assertIn("finds src/lending/loans.py", text)
        self.assertRegex(text, r"src/lending/loans.py:\d+: BAD")
        self.assertNotIn("report.py:", text.split("finds")[1])


class ReviewFlow(Flow):
    """The findings and the finished tasks that the review tests share."""

    P1: ClassVar[dict] = {
        "severity": "P1",
        "title": "Second renewal keeps the old due date",
        "task": "3",
        "where": "src/lending/loans.py:80",
        "description": [
            {"where": "src/lending/loans.py:80", "note": "trigger: second renewal"},
            {"where": "src/lending/loans.py:82-84", "note": "no error; breaks criterion 1.2"},
        ],
        "impact": "A member keeps a book for ever.",
        "blocker": "flow: renew a loan on its due date",
        "level": 2,
        "ran": "read loans.py:80",
        "proof": "loans.py:80 has no check",
        "fix": "// src/lending/loans.py:80-81\n+    check()",
    }
    P2: ClassVar[dict] = {k: v for k, v in P1.items() if k != "blocker"} | {"severity": "P2"}
    P3: ClassVar[dict] = dict(
        P2,
        severity="P3",
        title="Possible Mysterious Name",
        task="1",
        where="src/lending/catalog.py:5",
        description=[{"where": "src/lending/catalog.py:5", "note": "name `x` with no meaning"}],
        impact="Slower reading.",
    )
    P4: ClassVar[dict] = dict(
        P2,
        severity="P4",
        title="Typo in a comment",
        task="1",
        where="src/lending/report.py:2",
        description=[{"where": "src/lending/report.py:2", "note": "`renwal` in a comment"}],
        impact="None.",
    )

    def done(self):
        self.to_execute()
        self.all_waves()


class ReviewTests(ReviewFlow):
    def test_two_briefs_with_their_sources(self):
        self.put("CLAUDE.md", "# Rules\n")
        self.put("CODING_STANDARDS.md", "# Rules\n")
        skill = ".claude/skills/coding-standards"
        shutil.copytree(ROOT / "tests/standards/coding-standards", self.repo / skill)
        self.done()
        spec, standards = ((self.work / f"brief-review-{a}.md").read_text() for a in ("spec", "standards"))
        self.assertIn("AXIS spec ROUND 1 KIND full", spec)
        self.assertRegex(spec, r"IN \S*interview.md \S*requirements.md \S*design.md \S*tasks.md")
        self.assertIn(f"DIFF git diff --merge-base {self.state['base_commit']}", spec)
        self.assertNotIn("SOURCES", spec)
        self.assertIn(
            f"SOURCES {skill}/SKILL.md CLAUDE.md CODING_STANDARDS.md",
            standards,
        )
        self.assertIn(f"\nRULES {skill}/rules\nRULE code-conventions/loan-changes-in-library (HIGH) ", standards)
        self.assertIn("\nRULE testing-standards/one-rule-in-each-test (MEDIUM) ", standards)
        self.assertNotIn("RULE git-workflow", standards)  # no note selected it
        self.assertNotIn("RULE", spec)
        self.assertRegex(standards, r"SOURCES .* README\.md")
        self.assertIn("templates/smells.md", standards)
        self.assertNotIn("PREVIOUS", standards)
        self.assertRegex(standards, r"\nSECURITY .+/app-security/SKILL\.md\nDEVSECOPS .+/devsecops/SKILL\.md\n")
        self.assertNotIn("SECURITY", spec)

    def test_gate_needs_both_axes_in_the_right_form(self):
        self.done()
        self.review(1)
        (self.work / "reports/review-1-standards.json").unlink()
        self.assertIn("MISSING", self.stops(1, "gate"))
        self.put(
            f".specs/{self.name}/.flow/reports/review-1-standards.json",
            '{"axis": "standards", "findings": [{"severity": "high"}]}',
        )
        self.assertIn('"severity": "P0-P4"', self.stops(1, "gate"))

    def test_gate_checks_the_form_of_each_finding(self):
        self.done()
        place = "src/lending/loans.py:80"
        bad = (
            ({"description": []}, "no location"),
            ({"description": [{"where": "src/lending/loans.py", "note": "x"}]}, "is not <path>:<line>"),
            ({"description": [{"where": "/repo/loans.py:80", "note": "x"}]}, "is not <path>:<line>"),
            ({"description": [{"where": "~/.gitignore_global:2", "note": "x"}]}, "is not <path>:<line>"),
            ({"description": [{"where": "./loans.py:80", "note": "x"}]}, "is not <path>:<line>"),
            ({"description": [{"where": place, "note": "a\nb"}]}, "one line of text"),
            ({"description": [{"where": place, "note": ""}]}, "one line of text"),
            ({"fix": "+    check()"}, "fix has no line //"),
            ({"description": "A second renewal raises no error."}, "must be {"),
            ({"description": [{"where": place}]}, "must be {"),
            ({"blocker": ""}, "blocker must be"),
            ({"blocker": "rare: a PNG with gamma"}, "blocker must be"),
            ({"severity": "P2"}, "a finding with a blocker is P0 or P1"),
            ({"same_as": "P1-2"}, "same_as must name"),
        )
        for change, message in bad:
            with self.subTest(message=message, change=change):
                self.review(1, spec=[self.P1 | change])
                self.assertIn(message, self.stops(1, "gate"))
        self.review(1, spec=[self.P1 | {"blocker": ""}], standards=[self.P4 | {"description": []}])
        out = self.stops(1, "gate")
        self.assertIn("review-1-spec.json", out)
        self.assertIn("review-1-standards.json", out)
        self.review(1, spec=[self.P1 | {"fix": "git add -f a.md"}])
        self.assertIn("not a $ <command>", self.stops(1, "gate"))
        good = [
            {"where": ".github/ci.yml:3", "note": " ".join(["word"] * 20)},
            {"where": "app/[id]/my page.tsx:1-9", "note": "a; b"},
        ]
        self.review(1, spec=[self.P1 | {"description": good, "fix": "$ git add -f a.md"}])
        self.ok("gate")
        report = (self.dir / "reviews/review-1.md").read_text()
        self.assertIn("  - `app/[id]/my page.tsx:1-9` - a; b", report)
        self.assertIn("```bash\n$ git add -f a.md\n```", report)

    def report(self, n):
        return (self.dir / f"reviews/review-{n}.md").read_text()

    def test_the_chat_gets_the_verdict_and_a_link(self):
        self.done()
        self.review(1, spec=[self.P1], standards=[self.P3, self.P4])
        out = self.ok("gate")
        link = f"[review-1.md](.specs/{self.name}/reviews/review-1.md)"
        self.assertIn("SAY **Not ready to merge: 1 blocker.** Findings: P1 1 · P3 1 · P4 1. 2 go to later work.", out)
        self.assertIn(link, out)
        self.assertIn("BLOCKER P1-1 Second renewal keeps the old due date (flow: renew a loan on its due date)", out)
        self.assertIn("LATER P3-1", out)
        self.assertIn("a short check writes a second report, review-2.md", out)
        for part in ("Proof", "Recommended Fix", "Safe because", "loans.py:80 has no check"):
            self.assertNotIn(part, out)
        report = self.report(1)
        for part in (
            f"## Report: {self.name}\n",
            "## 🛑 Not ready to merge: 1 blocker\n",
            "**Blockers:**\n\n- 🟠 [P1-1] [High] Second renewal keeps the old due date\n\n**Later:**\n\n- 🔵 [P3-1]",
            "- **Description:**\n  - `src/lending/loans.py:80` - trigger: second renewal\n  - `src/lending/loans.py:82-84` - no error; breaks criterion 1.2\n- **Impact:** A member",
            "- **Blocks the merge:** flow: renew a loan on its due date",
            "```diff",
            "**Proof:** level 2 (pointed at the line): read loans.py:80\n```\nloans.py:80 has no check\n```",
            "- Safe because: renew changes only the due date (level 4",
            "- Cleared: late_fee: no caller changed",
            "- Before you merge: python3 check.py",
        ):
            self.assertIn(part, report)

    def test_a_blocker_gets_a_decision_a_fix_and_one_check(self):
        self.done()
        self.review(1, spec=[self.P1], standards=[self.P3, self.P4])
        self.ok("gate")
        self.assertIn("decide each blocker first (P1-1)", self.stops(2, "approve", "--quote", "ship it"))
        self.stops(2, "review")
        self.assertIn("no decision for P1-1", self.stops(2, "decide", "--later", "P4-1", "--quote", "x"))
        self.assertIn("needs ID=reason", self.stops(2, "decide", "--fix", "P1-1", "--wontfix", "P3-1", "--quote", "x"))
        out = self.ok("decide", "--fix", "P1-1", "--wontfix", "P3-1=team style", "--quote", "fix the first")
        self.assertIn("REWORK task 3", out)
        self.assertIn("SAY A short check of the fixes follows. It writes a second report, review-2.md.", out)
        tasks = (self.dir / "tasks.md").read_text()
        self.assertIn("- [ ] 3.3 Fix [R1 P1-1] Second renewal keeps the old due date", tasks)
        self.assertNotIn("P4-1", tasks)  # a later finding has no copy in the plan
        for part in ("**Decision:** fix, in task 3", "**Decision:** won't fix: team style", "**Decision:** fix later"):
            self.assertIn(part, self.report(1))
        self.assertEqual([t for t, v in self.state["tasks"].items() if v["status"] == "pending"], ["3", "4"])
        self.assertIn("TASK 3", self.ok("wave"))
        extract = (self.work / "extracts/task-3.md").read_text()
        self.assertIn("[P1-1] src/lending/loans.py:80", extract)
        self.assertIn("  - `src/lending/loans.py:82-84` - no error; breaks criterion 1.2", extract)
        self.assertIn("fix the first", extract)
        self.change_code()
        self.ok("green", "3")
        out = self.ok("wave")
        self.assertIn("REVIEW round 2 check.", out)
        self.assertEqual(out.count("\nBRIEF "), 1)
        self.assertIn("- [x] 3.3 Fix [R1 P1-1]", (self.dir / "tasks.md").read_text())
        brief = (self.work / "brief-review-spec.md").read_text()
        self.assertIn("ROUND 2 KIND check", brief)
        self.assertIn(f"PREVIOUS .specs/{self.name}/reviews/review-1.md", brief)
        self.assertRegex(brief, r"KNOWN \[R1 P3-1\] src/lending/catalog.py:5: .* Decision: won't fix: team style")
        self.assertIn("KNOWN [R1 P4-1]", brief)
        self.assertNotIn("KNOWN [R1 P1-1]", brief)
        diff = next(line for line in brief.splitlines() if line.startswith("DIFF "))[5:]
        shown = subprocess.run(diff, shell=True, cwd=self.repo, capture_output=True, text=True, check=True).stdout
        self.assertIn("+# the fix", shown)
        self.assertEqual(shown.count("diff --git"), 1)
        self.review(2)
        out = self.ok("gate")
        self.assertIn("SAY **Ready to merge.** Findings: none.", out)
        self.assertIn(f"## Report: {self.name} (check of the fixes of review-1.md)", self.report(2))
        self.assertIn("DONE", self.ok("approve", "--quote", "ship it"))
        self.assertEqual(
            sorted(p.name for p in (self.dir / "reviews").glob("review-*.md")), ["review-1.md", "review-2.md"]
        )

    def change_code(self):
        path = self.repo / "src/lending/loans.py"
        path.write_text(path.read_text() + "# the fix\n")

    def test_no_blocker_is_ready_and_needs_no_decision(self):
        self.done()
        self.review(1, spec=[self.P2], standards=[self.P4])
        out = self.ok("gate")
        self.assertIn("SAY **Ready to merge.** Findings: P2 1 · P4 1. 2 go to later work.", out)
        self.assertNotIn("BLOCKER", out)
        out = self.ok("approve", "--quote", "ship it")
        self.assertIn("DONE", out)
        self.assertRegex(out, r"LATER 2 findings in the last report: P2-1, P4-1\..+phases/review\.md")
        self.assertNotIn("[R1", (self.dir / "tasks.md").read_text())
        self.assertEqual(self.report(1).count("**Decision:** fix later: below the quality bar"), 2)

    def test_the_user_can_fix_a_finding_below_the_bar(self):
        self.done()
        self.review(1, spec=[self.P2], standards=[self.P4])
        self.ok("gate")
        out = self.ok("decide", "--fix", "P2-1", "--quote", "fix the first one too")
        self.assertNotIn("second report", out)
        self.ok("wave")
        self.ok("green", "3")
        out = self.ok("wave")
        self.assertIn("FIXED review 1", out)
        self.assertIn("SAY **Ready to merge.**", out)
        self.assertIn("FIXED", self.ok("gate"))
        self.assertIn("DONE", self.ok("approve", "--quote", "ship it"))

    def test_another_review_is_full_and_knows_the_later_findings(self):
        self.done()
        self.review(1, standards=[self.P4])
        self.ok("gate")
        self.assertIn("REVIEW round 2 full.", self.ok("review"))
        standards = (self.work / "brief-review-standards.md").read_text()
        self.assertIn("KNOWN [R1 P4-1]", standards)
        self.assertIn("DIFF git diff --merge-base", standards)
        self.assertIn("DONE", self.ok("approve", "--quote", "no, finish now"))
        self.assertIn("**Review 2:** did not run to its end. The user said: no, finish now", self.report(1))

    def test_the_first_review_cannot_be_skipped(self):
        self.done()
        self.assertIn("no gate is open", self.stops(2, "approve", "--quote", "ship it"))

    def test_proven_blocker_reworks_once_and_the_message_says_so(self):
        self.done()
        proven = dict(self.P1, level=4, proof="$ python3 renew_twice.py\nno error")
        self.review(1, spec=[proven], standards=[self.P4])
        out = self.ok("gate")
        self.assertIn("REWORK automatic, 1 round at most: P1-1 task 3", out)
        self.assertIn("SAY **Not ready to merge: 1 blocker.**", out)
        self.assertIn("Then a short check of the fixes writes a second report, review-2.md.", out)
        self.assertIn("fix (automatic", self.report(1))
        self.assertNotIn("P4-1", (self.dir / "tasks.md").read_text())
        self.assertIn("TASK 3", self.ok("wave"))
        self.ok("green", "3")
        self.assertIn("REVIEW round 2 check.", self.ok("wave"))
        self.review(2, spec=[proven])
        out = self.ok("gate")
        self.assertIn("GATE review", out)
        self.assertIn("BLOCKER P1-1", out)
        self.ok("decide", "--fix", "P1-1", "--quote", "fix it")
        self.ok("wave")
        self.ok("green", "3")
        self.assertIn("FIXED review 2", self.ok("wave"))

    def test_the_user_can_finish_with_no_check_of_the_fix(self):
        self.done()
        self.review(1, spec=[dict(self.P1, level=4)])
        self.ok("gate")
        self.ok("wave")
        self.assertIn("no gate is open", self.stops(2, "approve", "--quote", "finish"))
        self.ok("green", "3")
        self.assertIn("If the user wants no such review", self.ok("wave"))
        self.assertIn("DONE", self.ok("approve", "--quote", "finish, no other review"))

    def test_the_same_kind_again_needs_a_rule(self):
        self.done()
        self.review(1, spec=[self.P1])
        self.ok("gate")
        self.ok("decide", "--fix", "P1-1", "--quote", "fix it")
        self.ok("wave")
        self.ok("green", "3")
        self.ok("wave")
        self.review(2, spec=[dict(self.P1, level=4, same_as="R1 P1-1")])
        out = self.ok("gate")
        self.assertIn("SAME KIND P1-1 as R1 P1-1", out)
        self.assertIn("- **Same kind as:** R1 P1-1", self.report(2))
        self.assertIn("use --rule", self.stops(2, "decide", "--fix", "P1-1", "--quote", "fix it"))
        self.assertIn("--rule needs ID=rule", self.stops(2, "decide", "--rule", "P1-1", "--quote", "x"))
        self.ok("decide", "--rule", "P1-1=Refuse each renewal after the first", "--quote", "use the rule")
        self.assertIn("with a general rule: Refuse each renewal after the first", self.report(2))
        self.ok("wave")
        extract = (self.work / "extracts/task-3.md").read_text()
        self.assertIn("The rule of the user: Refuse each renewal after the first", extract)

    def test_fix_of_a_p4_finding_is_not_a_property(self):
        self.done()
        self.review(1, standards=[dict(self.P4, task="3")])
        self.ok("gate")
        self.assertIn("REWORK task 3", self.ok("decide", "--fix", "P4-1", "--quote", "fix it"))
        self.assertIn("- [ ] 3.3 Fix [R1 P4-1] Typo in a comment", (self.dir / "tasks.md").read_text())
        self.assertIn("**Decision:** fix, in task 3", (self.dir / "reviews/review-1.md").read_text())

    def test_one_bug_of_two_axes_is_one_finding(self):
        self.done()
        twin = dict(
            self.P2,
            severity="P2",
            title="Renew raises no error twice",
            where="src/lending/loans.py:79-81",
            description=[{"where": "src/lending/loans.py:79-81", "note": "breaks err-loan-error"}],
        )
        other = dict(self.P4, where="src/lending/catalog.py:3")
        self.review(1, spec=[self.P1], standards=[twin, other])
        out = self.ok("gate")
        self.assertIn("Findings: P1 1 · P4 1.", out)
        out = self.report(1)
        self.assertIn(
            "- **Also found by the Standards axis (P2):** Renew raises no error twice\n  - `src/lending/loans.py:79-81` - breaks err-loan-error\n",
            out,
        )
        self.assertNotIn("[P2-1]", out)
        self.assertEqual([f["id"] for f in self.state["review"]["findings"]], ["P1-1", "P4-1"])
        self.assertIn("REWORK task 3", self.ok("decide", "--fix", "P1-1", "--later", "P4-1", "--quote", "fix the bug"))

    def test_files_of_a_fix_are_allowed_for_its_task(self):
        self.done()
        fix = "// README.md:3\n+Renew a loan once.\n// docs/loan rules.md:1-2\n+Once.\n// src/lending/loans.py:80-81\n+    check()\n// a note: no path"
        self.review(1, spec=[dict(self.P1, fix=fix)])
        self.ok("gate")
        self.ok("decide", "--fix", "P1-1", "--quote", "fix it")
        self.assertEqual(
            [(d["task"], d["file"]) for d in self.state["deviations"]],
            [("3", "README.md"), ("3", "docs/loan rules.md")],
        )
        self.ok("wave")
        self.assertIn(
            "You may also change: README.md, docs/loan rules.md.", (self.work / "extracts/task-3.md").read_text()
        )

    def test_fix_of_the_final_task_goes_to_the_owner_of_the_file(self):
        self.done()
        self.review(1, spec=[dict(self.P1, task="4")])
        self.ok("gate")
        self.assertIn("REWORK task 1", self.ok("decide", "--fix", "P1-1", "--quote", "fix it"))
        self.assertIn("- [ ] 1.4 Fix [R1 P1-1]", (self.dir / "tasks.md").read_text())

    def test_no_finding_finishes_or_reviews_again(self):
        self.done()
        self.review(1)
        self.assertIn("SAY **Ready to merge.**", self.ok("gate"))
        self.assertIn("ROUND 2", (self.ok("review"), (self.work / "brief-review-spec.md").read_text())[1])

    def test_reject_needs_a_task(self):
        self.done()
        self.review(1)
        self.ok("gate")
        self.assertIn("--task", self.stops(2, "reject", "--note", "Rename it."))
        self.assertIn("REWORK task 1", self.ok("reject", "--note", "Rename it.", "--task", "1"))

    def test_fixed_point(self):
        self.done()
        self.assertIn("not a commit", self.stops(2, "set", "base_commit", "no-such-ref"))
        out = self.ok("set", "base_commit", "HEAD")
        self.assertRegex(out, r"SET base_commit=[0-9a-f]{40}")
        self.assertIn("REVIEW round 1 full.", out)
        head = self.state["base_commit"]
        self.assertIn(f"BASE {head}", (self.work / "brief-review-spec.md").read_text())


class ReviewSyncTests(ReviewFlow):
    """A plan change during the review or during its fixes."""

    def edit(self):
        self.change(
            "requirements", "1. WHEN a member renews an active loan on", "1. WHEN a member renews one active loan on"
        )

    def sync(self):
        self.edit()
        self.ok("sync", "--take")
        self.ok("next")
        self.assertIn("UNCHANGED design, tasks", self.ok("gate"))
        self.ok("approve", "--quote", "yes")

    def run_open_tasks(self):
        out = self.ok("wave")
        while "ALL TASKS DONE" not in out:
            for t, v in self.state["tasks"].items():
                if v["status"] == "queued":
                    self.ok("green", t)
            out = self.ok("wave")
        return out

    def test_sync_during_the_fixes_keeps_the_note_and_needs_a_new_review(self):
        self.done()
        self.review(1, spec=[self.P1])
        self.ok("gate")
        self.ok("decide", "--fix", "P1-1", "--quote", "fix it")
        self.sync()
        self.assertIn("[P1-1] src/lending/loans.py:80", self.state["tasks"]["3"]["rework"])
        self.assertTrue(self.state["tasks"]["3"]["again"])
        out = self.run_open_tasks()
        self.assertIn("NEXT review", out)
        self.assertNotIn("FIXED", out)
        self.assertIn("ROUND 2 KIND full", (self.work / "brief-review-spec.md").read_text())
        self.stops(2, "approve", "--quote", "finish")

    def test_reports_from_before_a_sync_do_not_count(self):
        self.done()
        self.review(1)
        self.sync()
        self.run_open_tasks()
        self.assertIn("MISSING", self.stops(1, "gate"))
        self.review(2)
        self.assertIn("review-2.md", self.ok("gate"))

    def test_a_changed_plan_cannot_finish(self):
        self.done()
        self.review(1, standards=[self.P4])
        self.edit()
        self.assertIn("CHANGED requirements.md", self.stops(4, "gate"))
        self.change("requirements", "renews one active", "renews an active")
        self.ok("gate")
        self.change("tasks", "## Notes", "A new line.\n\n## Notes")
        self.assertIn("CHANGED tasks.md", self.stops(4, "decide", "--later", "P4-1", "--quote", "later"))
        self.change("tasks", "A new line.\n\n## Notes", "## Notes")
        self.ok("decide", "--later", "P4-1", "--quote", "later")
        self.edit()
        self.assertIn("sync", self.stops(4, "approve", "--quote", "ship it"))
        self.stops(4, "review")
        self.change("requirements", "renews one active", "renews an active")
        self.assertIn("DONE", self.ok("approve", "--quote", "ship it"))

    def test_reject_needs_the_decisions_first(self):
        self.done()
        self.review(1, spec=[self.P1])
        self.ok("gate")
        self.assertIn("decide each blocker first", self.stops(2, "reject", "--note", "Rename it.", "--task", "1"))
        self.assertEqual(list((self.work / "reports").glob("feedback-review-*")), [])
        self.ok("decide", "--wontfix", "P1-1=accepted", "--quote", "no")
        self.assertIn("REWORK task 1", self.ok("reject", "--note", "Rename it.", "--task", "1"))


class SyncTests(Flow):
    def test_changed_requirement(self):
        self.to_execute()
        self.first_wave()
        self.assertIn("IN SYNC", self.ok("sync"))
        # the meaning of 1.1 changes; task 1 cites it and task 2 does not
        self.change(
            "requirements", "1. WHEN a member renews an active loan on", "1. WHEN a member renews one active loan on"
        )
        self.assertIn("CHANGED requirements.md", self.stops(4, "wave"))
        self.stops(4, "next")
        out = self.ok("sync", "--take")
        self.assertIn("STALE requirements design tasks", out)
        self.ok("next")
        self.assertIn("UNCHANGED design, tasks", self.ok("gate"))
        self.ok("approve", "--quote", "yes")
        status = {t: v["status"] for t, v in self.state["tasks"].items()}
        self.assertEqual(status, {"1": "pending", "2": "done", "3": "pending", "4": "pending"})

    def test_a_sync_before_the_plan_goes_back_to_the_open_phase(self):
        self.intake()
        self.phase("requirements")
        old, new = "1. WHEN a member renews an active loan on", "1. WHEN a member renews one active loan on"
        self.change("requirements", old, new)
        self.assertIn("STALE requirements\n", self.ok("sync"))
        self.ok("next")
        self.change("requirements", new, old)  # nothing is left to approve
        self.assertIn("NO CHANGE requirements", self.ok("gate"))
        self.assertEqual(self.state["phase"], "design")

    def test_checkbox_edit_is_not_a_change(self):
        self.to_execute()
        self.change("tasks", "- [ ] 1.1 ", "- [x] 1.1 ")
        self.assertIn("IN SYNC", self.ok("sync"))

    def test_a_phase_cannot_change_an_approved_artifact(self):
        self.intake()
        self.phase("requirements")
        self.phase("design")
        self.ok("next")
        self.artifact("tasks")
        self.change("design", "counts the renewal", "does not count the renewal")
        self.assertIn("must not change an approved artifact", self.stops(4, "gate"))


class DesignFirst(Flow):
    good = "good-design-first"
    workflow = "design-first"

    def test_order(self):
        for file in ("SKILL.md", "features/README.md"):  # the good spec uses this skill
            self.put(f".claude/skills/verify-lending/{file}", "x\n")
        self.intake()
        self.ok("next", "--take")
        self.assertIn("PRINCIPLES ", self.brief)
        self.artifact("design")
        p = self.dir / "design.md"
        final = p.read_text()
        p.write_text(re.sub(r"\(\d+\.\d+(?:, \d+\.\d+)*\)$", "(pending)", final, flags=re.MULTILINE))
        self.ok("gate")
        self.assertNotIn("ADR", self.ok("approve", "--quote", "yes"))  # the requirements phase can change the design
        self.stops(2, "decisions")
        self.ok("next")
        self.assertNotIn("PRINCIPLES", self.brief)
        self.artifact("requirements")
        self.assertIn("CASE_REF", self.stops(1, "gate"))
        p.write_text(final)
        self.ok("gate")
        self.assertIn("ADR Ask the user", self.ok("approve", "--quote", "yes"))
        self.phase("tasks")
        self.assertEqual(self.state["phase"], "execute")


class Forms(Flow):
    """Each design goes down to the code. A bugfix and design-first change its parts."""

    def test_the_brief_names_only_the_forms_that_the_design_needs(self):
        import spec

        folder = ROOT / "skills/spec/templates"
        self.assertEqual(sorted(p.stem for p in folder.glob("design-*.md")), ["design-bugfix", "design-first"])
        for workflow, forms in (
            ("requirements-first", []),
            ("quick", []),
            ("bugfix", ["design-bugfix"]),
            ("design-first", ["design-first"]),
        ):
            with self.subTest(workflow=workflow):
                self.assertEqual(spec.design_forms({"workflow": workflow}), forms)
        self.intake()
        self.phase("requirements")
        self.ok("next")
        self.assertIn(f"\nTEMPLATE {folder / 'design.md'}\n", self.brief)


class Approach(Flow):
    ANSWER = "Q: | Approach | Cost |\n|---|---|\n| A job queue: Celery with Redis | One more server |\nA: yes, but use Taskiq"

    def test_the_design_waits_for_the_answer(self):
        self.intake(approach=False)
        self.phase("requirements")
        out = self.ok("next")
        self.assertIn("phases/approach.md", out)
        self.assertIn("requirements.md", re.findall(r"(?m)^IN (.+)$", out)[0])
        self.assertNotIn("BRIEF", out)
        for path in re.findall(r"^(?:READ|STACK) (.+)$", out, re.MULTILINE):
            self.assertTrue(Path(path).is_file(), path)
        self.artifact("design")
        self.assertIn("approach has no answer", self.stops(2, "gate"))
        self.stops(2, "approach")
        self.stops(2, "approach", "yes")  # the approaches are absent
        self.stops(2, "approach", self.ANSWER, "--none", "x")
        out = self.ok("approach", self.ANSWER)
        self.assertIn("phases/write.md", out)  # the same run continues, with no second next
        self.assertIn("BRIEF", out)
        self.assertIn("ANSWERS", self.brief)
        self.assertIn(self.ANSWER, (self.work / "interview.md").read_text())
        self.assertEqual(self.state["approach"]["answer"], "yes, but use Taskiq")
        self.ok("gate")

    def test_only_one_approach(self):
        self.intake(approach=False)
        self.phase("requirements")
        self.ok("next")
        self.assertIn("BRIEF", self.ok("approach", "--none", "one more field"))
        self.assertIn("no new library or server. one more field", (self.work / "interview.md").read_text())

    def test_an_early_answer_starts_no_phase(self):
        self.ok("new", "--workflow", "quick", "--request", "x")
        self.assertNotIn("BRIEF", self.ok("approach", self.ANSWER))
        self.assertIn("phases/write.md", self.ok("agree", INTENT, "--quote", "yes"))


SELECTED = (  # the part Design Approach of a design, after a choice of the user
    "### Design Approach\n\nOne module with the rules: the desk calls `Library`, and `Library` keeps the loans. The change keeps it.\n",
    """### Design Approach

**App:** Layered

- **Why:** the rules are few.
- **Rejected:** Vertical slice, because the flows share their rules.

```text
desk -> Library (rules) -> loans in memory
```

```text
src/
└── lending/  # the rules
tests/
```

| Folder | Holds | Can import |
|--------|-------|------------|
| `src/lending/` | Each rule | Nothing of the app |
""",
)


class NewProject(Flow):
    """A repository with no source code: the full library list, then the folders and the skills, then the design."""

    LIST = (
        "Q: | Need | Choice | Why |\n|---|---|---|\n| Server | FastAPI | the team knows Python |\n"
        "| Database | PostgreSQL | more than one writer |\n"
        "| Lint, Python | Ruff | the default |\n| Format, Python | Ruff | the default |\nA: yes, these"
    )
    TREE = "Q: by layer, or by feature?\nA: by layer\n\n```text\nsrc/\n└── lending/   # the rules\ntests/\n```"
    DESIGN = ("--design", "app=Layered")
    SKILL = ".claude/skills/verify-lending"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve() / "repo"
        self.repo.mkdir()
        self.dir = self.repo / ".specs" / self.name
        self.work = self.dir / ".flow"
        self.put("README.md", "# Lending\n")
        self.put("CLAUDE.md", "Use Python.\n")
        self.put("package.json", "{}\n")
        self.put("vite.config.ts", "export default {}\n")
        git = ("git", "-c", "user.name=t", "-c", "user.email=t@example.com")
        for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "start")):
            subprocess.run([*git, *args], cwd=self.repo, check=True, capture_output=True)

    def ok(self, command, *args):
        return super().ok(command, *args, *["--new-project"] * (command == "new"))

    def to_folders(self):
        self.intake(approach=False)
        self.phase("requirements")
        self.ok("next", "--take")
        return self.ok("approach", self.LIST, "--add", "lint=Ruff", "--add", "format=Ruff")

    def standards(self):
        """The good skill of the tests. Its globs name files that do not exist here."""
        shutil.copytree(ROOT / "tests/standards/coding-standards", self.repo / ".claude/skills/coding-standards")

    def test_the_order_of_the_steps(self):
        out = self.ok("new", "--workflow", "requirements-first", "--request", "x")
        self.assertIn("NEW PROJECT", out)
        self.agree()
        self.phase("requirements")  # no explorer ran, and no suite exists
        out = self.ok("next", "--take")
        self.assertIn("phases/approach.md", out)
        self.assertRegex(out, r"NEW PROJECT .* READ \S+/phases/project\.md\n")
        self.assertIn("library list", self.stops(2, "approach", "--none", "one way"))
        self.assertIn("--add lint", self.stops(2, "approach", self.LIST, "--add", "lint"))
        self.assertIn("approach has no answer", self.stops(2, "project", self.TREE))
        out = self.ok("approach", self.LIST, "--add", "lint=Ruff", "--add", "Python format=Ruff")
        self.assertIn("phases/project.md", out)
        self.assertNotIn("NEW PROJECT", out)  # that line is for the library list
        self.assertIn("ASK approach standards verify\n", out)
        self.assertNotIn("BRIEF", out)
        for path in re.findall(r"^(?:READ|STACK|VERIFY_GUIDE) (.+)$", out, re.MULTILINE):
            self.assertTrue(Path(path).is_file(), path)
        self.artifact("design")
        self.assertIn("folders of the new project", self.stops(2, "gate"))
        out = self.ok("project", self.TREE, *self.DESIGN, "--standards", "no", "--verify", "no")
        self.assertIn("phases/write.md", out)
        self.assertIn("DESIGN_APPROACH App=Layered\nFOLDERS src/ tests/", self.brief)
        self.assertNotIn("MOVE", self.brief)
        self.assertIn("CHECKS_ADD lint=Ruff\nCHECKS_ADD Python format=Ruff\nCHECKS_GUIDE ", self.brief)
        self.assertNotIn("VERIFY", self.brief)
        self.assertIn("A: by layer", (self.work / "interview.md").read_text())
        self.assertIn("DESIGN_APPROACH", self.stops(1, "gate"))
        self.change("design", *SELECTED)
        self.assertIn(
            "Design approach App: Layered. Why: the rules are few. Rejected: Vertical slice, because", self.ok("gate")
        )
        self.ok("approve", "--quote", "yes")
        self.assertIn("DECISION Design approach App: Layered. Why: ", self.ok("decisions"))

    def test_the_gate_shows_a_folder_outside_the_selected_tree(self):
        self.to_folders()
        self.ok("project", self.TREE, *self.DESIGN, "--standards", "no", "--verify", "no")
        self.artifact("design")
        self.change("design", *SELECTED)
        self.change("design", "!└── loans.py", "!├── loans.py\n+└── fees/\n+    └── late.py")
        self.assertNotIn("New folders", self.ok("gate"))  # a folder with no folder below it is free
        self.ok("reject", "--note", "Put the fees in a package of their own")
        self.ok("next")
        self.change("design", "+└── fees/\n+    └── late.py", "+└── fees.py\n+fees/\n+└── late.py")
        self.assertIn("  New folders outside the selected tree: fees\n", self.ok("gate"))

    def test_the_design_approach_needs_its_form(self):
        self.to_folders()
        more = ("--standards", "no", "--verify", "no")
        for design in ((), ("--design", "Layered"), ("--design", "app="), (*self.DESIGN, *self.DESIGN)):
            with self.subTest(design=design):
                self.assertIn("--design", self.stops(2, "project", self.TREE, *design, *more))
        self.assertIn(
            "only for a repository with code", self.stops(2, "project", self.TREE, *self.DESIGN, "--move", "all", *more)
        )
        self.assertIn("without this command", self.stops(2, "restructure", "use DDD"))

    def test_an_answer_needs_each_part(self):
        self.to_folders()
        answers = (*self.DESIGN, "--standards", "no", "--verify", "no")
        for text in ("yes", "Q: x\nA: y", self.TREE.replace("A: by layer", "A:"), self.TREE.replace("/", "")):
            with self.subTest(text=text):
                self.stops(2, "project", text, *answers)
        self.assertIn("--verify", self.stops(2, "project", self.TREE, *self.DESIGN, "--standards", "no"))
        self.assertIn("--standards", self.stops(2, "project", self.TREE, *self.DESIGN, "--verify", "no"))
        self.assertIn(
            "--tool", self.stops(2, "project", self.TREE, *self.DESIGN, "--standards", "no", "--verify", self.SKILL)
        )
        self.stops(
            2, "project", self.TREE, *self.DESIGN, "--standards", "no", "--verify", "skills/check", "--tool", "curl"
        )
        self.assertIsNone(self.state["project"])

    def test_the_design_waits_for_the_standards(self):
        self.to_folders()
        out = self.ok(
            "project", self.TREE, *self.DESIGN, "--standards", "yes", "--verify", self.SKILL, "--tool", "the shell"
        )
        self.assertIn("phases/companions.md", out)
        self.assertIn("WAIT standards: ", out)
        self.assertIn("COMMAND /sdd:spec-steering new spec loan-renewal", out)
        self.assertIn("CONTINUE /sdd:spec continue loan-renewal", out)
        prompt = re.findall(r"(?m)^PROMPT Read (.+) and do: new spec loan-renewal$", out)[0]
        self.assertIn("new spec <name>", Path(prompt).read_text())
        self.artifact("design")
        self.assertIn("waits for a skill", self.stops(2, "gate"))
        # a skill that a person wrote in another form also counts
        self.put(".claude/skills/coding-standards/SKILL.md", "---\nname: coding-standards\n---\n")
        self.assertIn("phases/write.md", self.ok("next"))
        self.assertIn("STANDARDS .claude/skills/coding-standards/SKILL.md", self.brief)
        self.assertIn(f"VERIFY {self.SKILL}/SKILL.md", self.brief)
        self.assertIn(f"VERIFY_SKILL {self.SKILL} does not exist yet", self.brief)

    def test_what_the_standards_leave_to_a_tool_reaches_the_setup_task(self):
        self.to_folders()
        self.ok("project", self.TREE, *self.DESIGN, "--standards", "no", "--verify", "no")
        settings = "- `ASYNC210` in `pyproject.toml`: no blocking call in a coroutine"
        (self.dir / "checks.md").write_text(
            f"# Checks\n\n## Lint and format\n\n{settings}\n\n## Tests\n\n- A price has 2 decimals\n"
        )
        self.artifact("design")
        self.change("design", *SELECTED)
        self.ok("gate")
        self.ok("approve", "--quote", "yes")
        self.ok("next")
        self.assertIn("PROPOSALS .specs/loan-renewal/checks.md\n", self.brief)
        self.artifact("tasks")
        self.change(
            "tasks", '"kind": "final",', '"kind": "final",\n      "checks": {"lint": ["true"], "format": ["true"]},'
        )
        self.change("tasks", '"tests/test_fee_guard.py"', '"tests/test_fee_guard.py", ".agents/hooks/check_file.py"')
        self.change("tasks", '"kind": "guard"', '"kind": "setup"')
        self.stops(1, "gate")  # a setup task has no test case, but the extract needs only its kind and its files
        path = self.work / "state.json"
        state = json.loads(path.read_text())
        state["tasks"] = {"2": {"kind": "setup", "status": "pending"}}
        path.write_text(json.dumps(state))
        self.ok("extract", "2")
        text = (self.work / "extracts/task-2.md").read_text()
        self.assertIn("## Checks", text)
        self.assertIn(settings, text)
        self.assertNotIn("A price has 2 decimals", text)

    def test_the_user_stops_the_wait(self):
        self.to_folders()
        self.ok("project", self.TREE, *self.DESIGN, "--standards", "yes", "--verify", "no")
        self.assertIsNone(self.state["lease"])
        self.assertIn("phases/write.md", self.ok("offer", "Q: wait?\nA: no, go on", "--no", "standards"))
        self.assertEqual(spec.answers(spec.Store(self.repo, self.name))["standards"]["quote"], "no, go on")

    def test_no_question_for_a_skill_that_exists(self):
        self.standards()
        self.put(f"{self.SKILL}/SKILL.md", "---\nname: verify-lending\n---\n")
        self.put(f"{self.SKILL}/features/README.md", "# Features\n")
        self.assertIn("ASK approach\n", self.to_folders())
        self.assertIn("phases/write.md", self.ok("project", self.TREE, *self.DESIGN))
        self.assertIn(f"VERIFY {self.SKILL}/SKILL.md", self.brief)
        self.assertNotIn("VERIFY_SKILL", self.brief)

    def test_the_agent_says_that_the_repository_is_new(self):
        self.assertNotIn("NEW PROJECT", super().ok("new", "--workflow", "quick", "--request", "x"))
        shutil.rmtree(self.dir)
        self.assertIn("NEW PROJECT", self.ok("new", "--workflow", "quick", "--request", "x"))
        shutil.rmtree(self.dir)
        self.stops(2, "new", "--workflow", "bugfix", "--request", "x", "--new-project")

    def test_the_other_workflows_have_the_step(self):
        for workflow in ("quick", "design-first"):
            with self.subTest(workflow=workflow):
                self.ok("new", "--workflow", workflow, "--request", "x")
                self.agree()
                self.assertIn("phases/project.md", self.ok("approach", self.LIST))
                shutil.rmtree(self.dir)


class NoOtherSkill(Flow):
    """A user can install the spec skill alone. The path line is then absent, and the research gives the options."""

    def test_the_spec_continues_with_research(self):
        absent = {word: Path("/absent/SKILL.md") for word in spec.ROUTES}
        companions = {name: Path("/absent/SKILL.md") for name in spec.COMPANIONS}
        (self.repo / ".specs/offers.json").unlink()
        with mock.patch.dict(spec.ROUTES, absent), mock.patch.dict(spec.COMPANIONS, companions):
            new = ("new", "--workflow", "quick", "--request", "x")
            self.assertEqual(self.ok(*new).count("RECOMMEND spec-"), 2)
            shutil.rmtree(self.dir)
            self.assertNotIn("RECOMMEND", self.ok(*new))  # one time in a repository
            shutil.rmtree(self.dir)
            self.intake(approach=False)
            self.ok("restructure", "use layers")
            self.phase("requirements")
            out = self.ok("next", "--take")
            self.ok("explore", "architecture", "stack")
            self.ok("research", "Slow jobs, Python")
            self.ok("analyze")
            out += self.ok("approach", "--none", "only the structure changes")
        self.assertIn("phases/design-approach.md", out)
        briefs = ("explore-architecture", "explore-stack", "options", "analyst")
        for text in (out, *((self.work / f"briefs/{name}.md").read_text() for name in briefs)):
            self.assertNotRegex(text, r"(?m)^(STACK|APPROACHES)\b")


class Restructure(Flow):
    """A repository with code: the user wants another design approach, so the design waits for the choice."""

    TREE = NewProject.TREE.replace("by layer, or by feature?", "Layered or Vertical slice? All now, or by module?")

    def test_the_question_comes_after_the_approach(self):
        self.intake(approach=False)
        self.assertIn("RESTRUCTURE", self.ok("restructure", "use  layers\nin this project"))
        self.phase("requirements")
        out = self.ok("next", "--take")
        self.assertIn("phases/approach.md", out)
        self.assertIn("RESTRUCTURE use layers in this project\n", out)
        out = self.ok("approach", "--none", "only the structure changes")
        self.assertIn("phases/design-approach.md", out)
        self.assertIn("design-approaches/SKILL.md\n", out)
        for path in re.findall(r"^(?:READ|STACK|APPROACHES) (.+)$", out, re.MULTILINE):
            self.assertTrue(Path(path).is_file(), path)
        self.assertNotIn("BRIEF", out)
        self.artifact("design")
        self.assertIn("design approach has no answer", self.stops(2, "gate"))
        self.assertIn("--move", self.stops(2, "project", self.TREE, "--design", "app=Layered"))
        self.assertIn("new project", self.stops(2, "project", self.TREE, "--verify", "no"))
        self.assertIn("phases/write.md", self.ok("project", self.TREE, "--design", "app=Layered", "--move", "modules"))
        self.assertIn("DESIGN_APPROACH App=Layered\nFOLDERS src/ tests/", self.brief)
        self.assertIn("MOVE modules\n", self.brief)
        self.assertIn("DESIGN_APPROACH", self.stops(1, "gate"))
        self.change("design", *SELECTED)
        self.ok("gate")
        self.assertIn("gate is open", self.stops(2, "restructure", "use slices"))
        self.ok("approve", "--quote", "yes")
        self.assertIn("another spec", self.stops(2, "restructure", "use slices"))

    def test_the_user_keeps_the_structure(self):
        self.intake()
        self.phase("requirements")
        self.ok("restructure", "use slices")
        self.assertIn("phases/design-approach.md", self.ok("next", "--take"))
        self.ok("project", self.TREE, "--design", "app=Layered", "--move", "none")
        self.assertNotIn("MOVE", self.brief)

    def test_no_question_without_the_words_of_the_user(self):
        self.intake()
        self.phase("requirements")
        self.assertNotIn("design-approach", self.ok("next", "--take"))
        self.assertIn("spec.py restructure", self.stops(2, "project", self.TREE, "--design", "app=Layered"))
        self.stops(2, "restructure", " ")

    def test_a_bugfix_moves_no_code(self):
        self.ok("new", "--workflow", "bugfix", "--request", "x")
        self.assertIn("bugfix", self.stops(2, "restructure", "use slices"))


class VerifySkillTask(VerifyFlow):
    """The task that creates the verify skill of a new project. The main agent does it, after the full suite."""

    def setUp(self):
        super().setUp()
        shutil.rmtree(self.repo / ".claude")

    def phase(self, kind):
        """The code of the fixture app stands for the code of the first tasks."""
        state = self.state
        state["project"] = {"folders": ["src", "tests"], "standards": "no", "verify": self.SKILL, "tool": "the shell"}
        (self.work / "state.json").write_text(json.dumps(state))
        return super().phase(kind)

    def artifact(self, kind):
        super().artifact(kind)
        if kind == "tasks":
            add_skill_task(self.dir, self.SKILL)

    def skill(self):
        shutil.copytree(ROOT / "tests/verify/verify-shop", self.repo / self.SKILL)
        for p in (self.repo / self.SKILL).rglob("*"):
            if p.is_file():
                p.write_text(p.read_text().replace("verify-shop", "verify-lending"))

    def test_the_main_agent_creates_the_skill(self):
        self.to_execute()
        self.all_waves()
        self.assertIn("MAIN 5 kind=verify-skill", self.last_out)
        self.assertNotIn("AGENT", self.last_out.split("MAIN 5")[1])
        text = (self.work / "extracts/task-5.md").read_text()
        for part in ("spec-setup/verify.md", "the shell", self.SKILL, "- V1: ", "green loan-renewal 5"):
            self.assertIn(part, text)
        self.assertIn("NOT GREEN 5", self.stops(1, "green", "5"))
        self.assertEqual(self.state["tasks"]["5"]["attempts"], 0)
        self.skill()
        self.ok("green", "5")
        out = self.ok("wave")
        self.assertIn("WAVE 3 OK", out)
        self.assertIn("TASK 6 kind=verify-app", out)
        self.assertEqual(self.state["verify_skills"], [f"{self.SKILL}/SKILL.md"])


class Explore(Flow):
    """One to three spec-explorers at the same time, each with its own brief and its own file."""

    def text(self, name):
        return (self.work / f"briefs/{name}.md").read_text()

    def test_one_brief_for_each_focus(self):
        self.ok("new", "--workflow", "requirements-first", "--request", "x")
        out = self.ok("explore", "behavior", "history", "domain: how do libraries limit renewals?")
        self.assertEqual(re.findall(r"explore-(\w+)\.md", out), ["behavior", "history", "domain"])
        self.assertIn("FIND the test commands\n", self.text("explore-behavior"))
        self.assertNotIn("FIND", self.text("explore-history"))  # one explorer runs the suite
        self.assertIn("FOCUS domain: how do libraries limit renewals?\n", self.text("explore-domain"))
        outs = [re.findall(r"(?m)^OUT (.+)$", self.text(f"explore-{k}"))[0] for k in ("behavior", "history", "domain")]
        self.assertEqual(len(set(outs)), 3)
        self.note(TESTS)
        self.ok("explore", "behavior")
        self.assertNotIn("FIND the test commands", self.text("explore-behavior"))

    def test_the_limits(self):
        self.ok("new", "--workflow", "requirements-first", "--request", "x")
        for focus in (["code"], ["behavior", "behavior"], ["domain"], ["behavior", "history", "domain: x", "stack"]):
            with self.subTest(focus=focus):
                self.stops(2, "explore", *focus)

    def test_a_technical_focus_waits_for_the_requirements(self):
        self.ok("new", "--workflow", "quick", "--request", "x")
        self.assertIn("after the requirements", self.stops(2, "explore", "behavior", "stack"))
        self.assertIn("after the requirements", self.stops(2, "research", "Slow jobs"))
        self.assertIn("phases/approach.md", self.agree())
        self.ok("explore", "architecture", "stack")
        self.assertIn("tech-stack/SKILL.md", self.text("explore-stack"))
        self.assertIn("FIND", self.text("explore-architecture"))

    def test_design_first_starts_with_the_technical_focus(self):
        self.ok("new", "--workflow", "design-first", "--request", "x")
        self.ok("explore", "architecture", "stack")


class Analyze(Flow):
    """spec-analyst runs only on request. The phase selects its job."""

    def job(self, *args):
        self.ok("analyze", *args)
        return (self.work / "briefs/analyst.md").read_text()

    def test_the_phase_selects_the_job(self):
        self.intake(approach=False)
        self.artifact("requirements")
        brief = self.job()
        self.assertIn("JOB requirements\n", brief)
        self.assertRegex(brief, r"IN .*interview.md .*requirements.md")
        self.assertIn("OUT .specs/loan-renewal/.flow/reports/analysis.json", brief)
        self.ok("gate")
        self.ok("approve", "--quote", "yes")
        self.put(f".specs/{self.name}/.flow/reports/approaches.json", "old")
        brief = self.job()
        self.assertIn("JOB approaches\n", brief)
        self.assertIn("tech-stack/SKILL.md", brief)
        self.assertFalse((self.work / "reports/approaches.json").exists())
        self.assertIn("JOB requirements\n", self.job("--job", "requirements"))

    def test_a_quick_spec_has_both_jobs(self):
        self.ok("new", "--workflow", "quick", "--request", "x")
        self.assertIn("JOB requirements\n", self.job())
        self.agree()
        self.assertIn("JOB approaches\n", self.job())
        self.ok("approach", Approach.ANSWER)
        self.assertIn("JOB requirements\n", self.job())

    def test_a_bug_needs_its_diagnosis(self):
        self.ok("new", "--workflow", "bugfix", "--request", "x")
        self.stops(2, "analyze")


class Research(Flow):
    """A need with no table: spec-explorer writes options.md before the question about the approach."""

    NEED = "Slow jobs, in Go"
    OPTIONS = f"""# Options: loan-renewal

## {NEED}

**Recommendation:** River 0.30. It uses the PostgreSQL that the app has
**Alternative:** Asynq. The app has Redis
**Cost:** two new tables
**Left out:** Machinery: it needs RabbitMQ

| Option | Use | Last release | Page |
|---|---|---|---|
| River | 4k stars | 0.30, 2026-12 | https://riverqueue.com/docs |
| Asynq | 12k stars | 0.26, 2026-11 | not checked |

- Insert the job in the transaction of the row https://riverqueue.com/docs/transactional-enqueueing
"""

    def setUp(self):
        super().setUp()
        self.intake(approach=False)
        self.phase("requirements")
        self.ok("next")

    @property
    def options_brief(self):
        return (self.work / "briefs/options.md").read_text()

    def test_the_brief_and_the_way_to_the_design(self):
        self.assertIn("BRIEF", self.ok("research", self.NEED))
        for line in ("FOCUS options", f"NEED {self.NEED}", "OUT .specs/loan-renewal/.flow/options.md", "interview.md"):
            self.assertIn(line, self.options_brief)
        self.ok("research", self.NEED, "Retry, in Go")  # a second call keeps the first need
        self.assertEqual(self.state["research"], [self.NEED, "Retry, in Go"])
        (self.work / "options.md").write_text(self.OPTIONS)
        self.assertIn('no part "## Retry, in Go"', self.stops(2, "approach", Approach.ANSWER))
        (self.work / "options.md").write_text(self.OPTIONS + self.OPTIONS.replace(self.NEED, "Retry, in Go"))
        self.ok("approach", Approach.ANSWER)
        self.assertIn("OPTIONS .specs/loan-renewal/.flow/options.md", self.brief)

    def test_a_question_for_options_at_the_design_gate(self):
        self.ok("research", self.NEED)
        (self.work / "options.md").write_text(self.OPTIONS)
        self.ok("approach", Approach.ANSWER)
        self.artifact("design")
        self.ok("gate")
        brief = self.brief
        self.ok("research", "Retry, in Go")  # "any better options for the retry?"
        self.assertEqual(self.brief, brief)
        self.assertEqual(re.findall(r"(?m)^NEED (.+)$", self.options_brief), ["Retry, in Go"])
        (self.work / "options.md").write_text(self.OPTIONS + self.OPTIONS.replace(self.NEED, "Retry, in Go"))
        self.assertNotIn("BRIEF", self.ok("approach", Approach.ANSWER.replace("Taskiq", "River")))
        self.assertEqual(self.state["approach"]["answer"], "yes, but use River")
        self.assertEqual(self.state["status"], "awaiting_approval")  # the gate stays open
        self.ok("research", self.NEED)  # a second question about one need asks again
        self.assertIn(f"NEED {self.NEED}", self.options_brief)
        self.stops(2, "research", " ")

    def test_the_form_of_the_options_is_guidance(self):
        self.ok("research", self.NEED)
        self.stops(2, "approach", Approach.ANSWER)
        (self.work / "options.md").write_text(f"## {self.NEED}\n\nOnly River fits: it needs no second server.\n")
        self.ok("approach", Approach.ANSWER)


class Asked(Flow):
    """The request asks for options, for example "any better options to do this?"."""

    WORDS = "Any better options to do this?"

    def ask(self, workflow):
        self.ok("new", "--workflow", workflow, "--request", f"renew a loan. {self.WORDS}")
        self.stops(2, "asked", " ")
        self.assertIn("ASKED", self.ok("asked", self.WORDS))
        self.ok("asked", self.WORDS)
        self.assertEqual(self.state["asked"], [self.WORDS])
        self.workflow = workflow
        self.note(TESTS)
        self.ok("log", "Q: Why?\nA: The desk is busy.")
        out = self.agree()
        self.assertIn("phases/options.md", self.stops(2, "asked", "x"))
        return out

    def test_the_question_about_the_approach_must_show_the_options(self):
        self.ask("requirements-first")
        self.phase("requirements")
        out = self.ok("next")
        self.assertIn(f"ASKED {self.WORDS}", out)
        self.assertIn("interview.md", out)
        self.assertIn(self.WORDS, self.stops(2, "approach", "--none", "no new need"))
        self.assertIn("BRIEF", self.ok("approach", Approach.ANSWER))

    def test_a_bugfix_gets_the_question_too(self):
        self.assertIn("phases/diagnose.md", self.ask("bugfix"))
        self.diagnose()
        self.assertIn(f"ASKED {self.WORDS}", self.ok("next"))


class OptionLinks(unittest.TestCase):
    def test_each_phase_with_a_question_names_the_step(self):
        skill = ROOT / "skills/spec"
        self.assertIn("phases/options.md", (skill / "SKILL.md").read_text())
        for phase in ("requirements", "approach", "write"):
            self.assertIn("`options.md`", (skill / f"phases/{phase}.md").read_text(), phase)


class Quick(Flow):
    workflow = "quick"

    def test_the_requirements_come_before_the_approach(self):
        self.assertIn("phases/requirements.md", self.ok("new", "--workflow", "quick", "--request", "x"))
        self.assertIn("phases/approach.md", self.agree())
        self.assertIn("phases/write.md", self.ok("approach", "--none", "one more field"))

    def test_one_gate_for_three_artifacts(self):
        self.intake()
        out = self.ok("next", "--take")
        self.assertIn("PHASE plan", out)
        self.assertIn("phases/write.md", out)
        self.assertIn("templates/rules.md", self.brief)
        folder = Path(re.findall(r"^PRINCIPLES (.+)$", self.brief, re.MULTILINE)[0])
        self.assertTrue((folder / "spec/principles/modules.md").is_file())  # the folder only, not a list of files
        for skill in (
            "design-patterns",
            "database-design",
            "tech-stack",
            "design-approaches",
            "app-security",
            "devsecops",
        ):
            self.assertTrue((folder / skill / "SKILL.md").is_file(), skill)
        self.assertNotIn("REPORT", self.brief)
        self.artifact("requirements")
        self.assertIn("MISSING", self.stops(1, "gate"))
        self.artifact("design")
        self.artifact("tasks")
        out = self.ok("gate")
        self.no_optional()
        for part in ("requirements.md", "design.md", "tasks.md", "Flow Renew a loan: ", "Seam `Library`", "Wave 0"):
            self.assertIn(part, out)
        self.assertIn("ADR Ask the user", self.ok("approve", "--quote", "yes"))
        self.assertEqual(self.state["phase"], "execute")
        self.change("design", "counts the renewal", "marks the renewal")
        self.assertIn("STALE design tasks\nNEXT sync", self.ok("sync"))

    def test_sync_has_one_gate_that_shows_the_difference(self):
        self.intake()
        self.ok("next", "--take")
        for kind in ("requirements", "design", "tasks"):
            self.artifact(kind)
        self.ok("gate")
        self.no_optional()
        self.ok("approve", "--quote", "the first yes")
        self.change(
            "requirements", "1. WHEN a member renews an active loan on", "1. WHEN a member renews one active loan on"
        )
        self.assertIn("NEXT sync", self.ok("sync"))
        self.assertIn("phases/sync.md", self.ok("next"))
        self.assertIn("CHANGE .specs/loan-renewal/.flow/reports/change.diff", self.brief)
        self.assertIn("templates/requirements.md", self.brief)
        self.change("design", "counts the renewal", "marks the renewal")
        out = self.ok("gate")
        for part in (
            "requirements.md",
            "UNCHANGED tasks",
            "+1. WHEN a member renews one active",
            "+++ design.md",
            "OPTIONAL none.",
        ):
            self.assertIn(part, out)
        self.ok("approve", "--quote", "the second yes")
        self.assertEqual(self.state["phase"], "execute")
        quotes = {k: a["approved"]["quote"] for k, a in self.state["artifacts"].items()}
        self.assertEqual(
            quotes, {"requirements": "the second yes", "design": "the second yes", "tasks": "the first yes"}
        )
        self.assertNotIn("sync", self.state)


class Bugfix(Flow):
    good = "good-bugfix"
    workflow = "bugfix"

    def test_order(self):
        out = self.ok("new", "--workflow", "bugfix", "--request", "x")
        self.assertIn("phases/diagnose.md", out)
        self.assertNotIn("BRIEF", out)  # the symptoms come first
        self.assertIn("Correct result", self.stops(2, "agree", SYMPTOMS.replace("Correct", "Good")))
        self.assertIn("BRIEF", self.agree())
        self.diagnose()
        self.assertIn("phases/approach.md", self.ok("next"))
        self.assertIn("BRIEF", self.ok("approach", "--none", "a local fix: one guard in late_fee"))
        out = self.plan()
        self.assertIn("Expected Behavior (Correct) (1 criteria)", out)
        self.assertIn("CAUSE the guard lets day 0 through. `src/lending/loans.py:32`", out)
        self.assertIn("BASELINE exit=0", out)
        self.assertIn("Wave 0", out)
        self.ok("next")
        self.assertIn("kind=guard", self.ok("wave"))

    def test_sync_keeps_the_diagnosis(self):
        """After the fix, no command can be red again."""
        self.intake()
        self.diagnose()
        self.plan()
        self.change("bugfix", "## Introduction\n\n", "## Introduction\n\nA short note. ")
        self.assertIn("STALE bugfix design tasks", self.ok("sync"))
        self.ok("next")
        self.assertIn("diagnosis.md", self.brief)
        self.ok("gate")
        self.ok("approve", "--quote", "yes")
        self.assertEqual(self.state["phase"], "execute")


class DiagnoseDirtyTree(Flow):
    name, good, workflow = "late-fee", "good-bugfix", "bugfix"

    def test_the_work_of_the_user_is_not_a_probe(self):
        """The base is the tree at the start of the phase, not the last commit."""
        loans = self.repo / "src/lending/loans.py"
        loans.write_text(loans.read_text() + "# a note of the user\n")
        self.intake()
        self.diagnose()
        self.assertIn("a note of the user", loans.read_text())


class Diagnose(Flow):
    name, good, workflow = "late-fee", "good-bugfix", "bugfix"

    def setUp(self):
        super().setUp()
        self.intake()
        self.out = self.ok("next", "--take")

    def diagnosis(self, old="", new="", test=TEST_BUG):
        self.assertIn(old, DIAGNOSIS)
        (self.work / "diagnosis.md").write_text(DIAGNOSIS.replace(old, new) if old else DIAGNOSIS)
        self.put(BUG_FILE, test)

    def verify_skill(self):
        self.put(".claude/skills/verify-desk/SKILL.md", "x")
        self.put(".claude/skills/verify-desk/features/README.md", "x")

    def test_next_gives_the_brief(self):
        self.assertIn("phases/diagnose.md", self.out)
        self.assertNotIn("REPRODUCE", self.out)  # the repository has no verify skill
        for part in (
            "templates/diagnosis.md",
            "request.md",
            "ANSWERS .specs/late-fee/.flow/interview.md",
            "FIND the test commands",
            "OUT .specs/late-fee/.flow/diagnosis.md",
            "CHECK python3",
            "diagnosed late-fee",
        ):
            self.assertIn(part, self.brief)
        self.assertNotIn("LINT", self.brief)
        self.assertNotIn("REPORT", self.brief)  # the main agent makes the diagnosis, not a subagent

    def test_no_gate(self):
        self.diagnosis()
        self.assertIn("spec.py diagnosed", self.stops(2, "gate"))
        self.stops(2, "approve", "--quote", "yes")

    def test_a_red_command_ends_the_phase(self):
        self.diagnosis()
        out = self.ok("diagnosed")
        self.assertIn("DIAGNOSED late-fee exit=1", out)
        self.assertIn("NEXT plan", out)
        self.assertEqual(self.state["test_commands"], [SUITE])
        self.assertFalse((self.repo / BUG_FILE).exists())  # the next phases start from a clean tree
        self.assertEqual((self.work / "repro" / BUG_FILE).read_text(), TEST_BUG)
        self.ok("next")
        self.assertIn(".flow/diagnosis.md", self.brief)
        self.assertIn("phase", self.stops(2, "diagnosed"))

    def test_a_green_command_proves_nothing(self):
        self.diagnosis(test=TEST_BUG.replace("0.00", "0.25"))
        self.assertIn("passes", self.stops(1, "diagnosed"))
        self.assertTrue((self.repo / BUG_FILE).exists())

    def test_the_failure_must_be_the_symptom(self):
        self.diagnosis(test=TEST_BUG.replace("import unittest", "import unittest, absent_module"))
        self.assertIn("does not have the text", self.stops(1, "diagnosed"))

    def test_a_flaky_command(self):
        flaky = "import pathlib\nmark = pathlib.Path('.specs/late-fee/.flow/mark')\nfirst = not mark.exists()\nmark.touch()\n"
        self.diagnosis(test=flaky + TEST_BUG.replace('Decimal("0.00")', 'Decimal("0.00" if first else "0.25")'))
        self.assertIn("run 2", self.stops(1, "diagnosed"))

    def test_a_probe_that_stays(self):
        self.diagnosis()
        loans = self.repo / "src/lending/loans.py"
        before = loans.read_text()
        loans.write_text(before + "# [DEBUG-a4f2]\n")
        self.assertIn("LEFT src/lending/loans.py", self.stops(1, "diagnosed"))
        self.ok("diagnosed", "--allow", "src/lending/loans.py")  # the user changed it

    def test_a_second_run_keeps_the_first_base(self):
        self.diagnosis()
        loans = self.repo / "src/lending/loans.py"
        loans.write_text(loans.read_text() + "# [DEBUG-a4f2]\n")
        self.ok("next", "--take")
        self.assertIn("LEFT src/lending/loans.py", self.stops(1, "diagnosed"))

    def test_an_existing_test_file_is_not_moved(self):
        self.diagnosis("tests/test_due_date.py", "tests/test_loans.py")
        self.assertIn("is not a new file", self.stops(1, "diagnosed"))

    def test_the_form(self):
        for old, new, message in (
            ("**Symptom:** a return on the due date costs 0.25.", "", "Symptom"),
            ("**Proof:** with `<= 0` in the guard, the red command passes.", "**Proof:**", "Proof"),
            ("**Red output:** `Decimal('0.25') != Decimal('0.00')`", "", "Red output"),
            ("1. Check out", "Check out", "Steps"),
            ("loans.py:32", "loans.py", "file:line"),
            ("loans.py:32", "loans.py:9999", "file:line"),
            ("| confirmed |", "| false |", "confirmed"),
            ("| confirmed |", "| maybe |", "maybe"),
        ):
            with self.subTest(old=old, new=new):
                self.diagnosis(old, new)
                self.assertIn(message, self.stops(1, "diagnosed"))

    def test_the_user_continues_with_only_a_log(self):
        log = ".specs/late-fee/.flow/repro/desk.log"
        text = re.sub(r"(?m)^\*\*(Red command|Red output|Test):.*\n", "", DIAGNOSIS).replace(
            "| confirmed |", "| not tested |"
        )
        (self.work / "diagnosis.md").write_text(text)
        words = ("--not-reproduced", "continue with the log")
        self.assertIn('"**Log:**"', self.stops(1, "diagnosed", *words))
        (self.work / "diagnosis.md").write_text(text.replace("**Cause:", f"**Log:** `{log}`\n**Cause:"))
        self.assertIn("path of a file", self.stops(1, "diagnosed", *words))
        self.put(log, "fee 0.25\n")
        self.assertIn("Red command", self.stops(1, "diagnosed"))  # the normal way still needs a proof
        self.assertIn(
            f'NOT REPRODUCED The user said: "continue with the log". The log is {log}', self.ok("diagnosed", *words)
        )
        self.assertIn("NOT REPRODUCED The user said", self.plan())

    def test_only_the_app_shows_the_bug(self):
        self.verify_skill()
        out = self.ok("next", "--take")
        folder = ".specs/late-fee/.flow/evidence/reproduce"
        self.assertIn(
            f"REPRODUCE .specs/late-fee/.flow/repro/app.md SKILL .claude/skills/verify-desk/SKILL.md EVIDENCE {folder}",
            out,
        )
        self.diagnosis()
        (self.repo / BUG_FILE).unlink()
        text = re.sub(r"(?m)^\*\*Red output.*\n", "", DIAGNOSIS)
        text = re.sub(r"(?m)^\*\*Red command.*$", f"**Red command:** none\n**App evidence:** `{folder}`", text)
        text = re.sub(r"(?m)^\*\*Test:.*$", "**Test:** none", text)
        (self.work / "diagnosis.md").write_text(text)
        self.put(".claude/skills/verify-desk/SKILL.md", "x")
        self.assertIn(
            "MISSING",
            self.stops(
                1,
                "diagnosed",
                "--allow",
                ".claude/skills/verify-desk/SKILL.md",
                "--allow",
                ".claude/skills/verify-desk/features/README.md",
            ),
        )
        allow = (
            "--allow",
            ".claude/skills/verify-desk/SKILL.md",
            "--allow",
            ".claude/skills/verify-desk/features/README.md",
        )
        case = {"id": "R1", "result": "pass", "did": "return a book", "saw": "fee 0.25", "evidence": ["R1.txt"]}
        self.put(f"{folder}/R1.txt", "fee 0.25")
        self.put(f"{folder}/report.json", json.dumps({"cases": [case]}))
        self.assertIn("does not show the bug", self.stops(1, "diagnosed", *allow))
        self.put(f"{folder}/report.json", json.dumps({"cases": [{**case, "result": "fail"}]}))
        self.assertIn(f"DIAGNOSED late-fee EVIDENCE {folder}", self.ok("diagnosed", *allow))


if __name__ == "__main__":
    unittest.main()

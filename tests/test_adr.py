"""The good ADRs over the lending fixture, one bad case for each rule of adr.py, and the convention that it finds."""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/spec-adr"
SCRIPT = SKILL / "scripts/adr.py"
sys.path.insert(0, str(SCRIPT.parent))
import adr

OLD, LIMIT, RENEW = (p.name for p in sorted((ROOT / "tests/adr").glob("*.md")))
# rule, file, text to replace, new text, text in the finding
BAD = [
    ("NAME", RENEW, "# ADR-0003: Keep", "# ADR-0004: Keep", "# ADR-0003:"),
    ("NAME", RENEW, "# ADR-0003: Keep", "# Keep", "# ADR-0003:"),
    ("SECTION", RENEW, "## Consequences", "## Effects", 'no "## Consequences"'),
    (
        "SECTION",
        RENEW,
        "## Status\n\nAccepted\n\n## Date\n\n2026-03-02",
        "## Date\n\n2026-03-02\n\n## Status\n\nAccepted",
        "the order",
    ),
    ("SECTION", RENEW, "## Status\n\nAccepted", "## Status", '"## Status" has no content'),
    ("STATUS", RENEW, "\nAccepted\n", "\nApproved\n", '"Approved"'),
    ("DATE", RENEW, "2026-03-02", "2 March 2026", "YYYY-MM-DD"),
    ("DATE", RENEW, "2026-03-02", "2026-02-30", "YYYY-MM-DD"),
    ("ALTERNATIVE", RENEW, "- Rejected: two", "- Note: two", '"A Renewals module"'),
    ("ALTERNATIVE", OLD, "**No alternative recorded:** the", "The", "No alternative recorded"),
    (
        "SOURCE",
        RENEW,
        "`src/lending/loans.py`:",
        "`src/lending/renewals.py`:",
        "src/lending/renewals.py does not exist",
    ),
    ("SOURCE", RENEW, "`src/lending/loans.py`:", "`src/lending/loans.py` at `0123abc`:", "0123abc is not a commit"),
    (
        "SOURCE",
        RENEW,
        "`src/lending/loans.py`:",
        "`src/lending/gone.py` at `HEAD_COMMIT`:",
        "src/lending/gone.py is not in commit",
    ),
    ("SUPERSEDE", OLD, "Superseded by ADR-0002", "Accepted", "ADR-0001 must say"),
    ("SUPERSEDE", LIMIT, "Accepted. Supersedes ADR-0001.", "Accepted", "ADR-0002 must say"),
    ("SUPERSEDE", OLD, "Superseded by ADR-0002", "Superseded by ADR-0009", "ADR-0009 does not exist"),
    ("PLACEHOLDER", RENEW, "Members ask", "TODO. Members ask", "TODO"),
    ("PLACEHOLDER", RENEW, "Members ask", "<The problem in one sentence.>", "<The problem"),
    ("PLACEHOLDER", RENEW, "`src/lending/loans.py`:", "`<path>`:", "<path>"),
    ("LONG", RENEW, "Members ask", "x\n" * 80 + "Members ask", "The maximum is 80"),
]


class Repo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve() / "repo"
        subprocess.run(
            [sys.executable, str(ROOT / "evals/fixtures/make_repo.py"), str(self.repo)], check=True, capture_output=True
        )

    def put(self, path, text=""):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def run_adr(self, *args):
        r = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args], cwd=self.repo, capture_output=True, text=True, check=False
        )
        self.assertEqual(r.stderr, "")
        return r.returncode, r.stdout


class LintTests(Repo):
    def setUp(self):
        super().setUp()
        self.dir = self.repo / "docs/adr"
        self.reset()
        shutil.copytree(ROOT / "tests/specs/good-feature", self.repo / ".specs/loan-renewal")
        self.head = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=self.repo, capture_output=True, text=True, check=True
        ).stdout.strip()

    def reset(self):
        shutil.rmtree(self.dir, ignore_errors=True)
        shutil.copytree(ROOT / "tests/adr", self.dir)

    def change(self, file, old, new):
        p = self.dir / file
        self.assertIn(old, p.read_text())
        p.write_text(p.read_text().replace(old, new, 1))

    def test_the_good_adrs_have_no_finding(self):
        self.assertEqual(adr.lint(self.dir), [])
        self.assertEqual(self.run_adr("lint", "docs/adr"), (0, "errors=0\n"))

    def test_each_rule_reports_its_bad_case(self):
        for rule, file, old, new, message in BAD:
            with self.subTest(f"{rule} {message}"):
                self.reset()
                self.change(file, old, new.replace("HEAD_COMMIT", self.head))
                found = adr.lint(self.dir)
                self.assertTrue([f for f in found if f" error {rule} " in f and message in f], found)

    def test_a_number_is_used_one_time(self):
        self.put("docs/adr/0003-use-a-queue.md", (self.dir / RENEW).read_text())
        self.assertIn("NUMBER", " ".join(adr.lint(self.dir)))
        self.put("docs/adr/3-use_a_queue.md", "")
        self.assertIn("3-use_a_queue.md:1 error NAME the file name", " ".join(adr.lint(self.dir)))

    def test_tables_have_each_rule_of_the_script(self):
        rules = set(re.findall(r'"([A-Z]{4,})",\s+(?:f?["\']|message)', SCRIPT.read_text()))
        self.assertEqual(rules, {b[0] for b in BAD} | {"NUMBER"})

    def test_a_replaced_adr_can_be_replaced_again(self):
        self.change(LIMIT, "Accepted. Supersedes ADR-0001.", "Superseded by ADR-0003")
        self.change(RENEW, "\nAccepted\n", "\nAccepted. Supersedes ADR-0002.\n")
        self.assertEqual(adr.lint(self.dir), [])

    def test_a_source_can_name_a_deleted_file_with_its_commit(self):
        subprocess.run(["git", "rm", "-q", "src/lending/report.py"], cwd=self.repo, check=True)
        self.change(RENEW, "`src/lending/loans.py`:", f"`src/lending/report.py:8` at `{self.head}`:")
        self.assertEqual(adr.lint(self.dir), [])

    def test_code_and_routes_are_not_placeholders_or_paths(self):
        self.change(RENEW, "Members ask", "`dict[int, <a loan>]` and `POST /loans/<id>`. Members ask")
        self.change(RENEW, "`Library` and `late_fee`", "`Library.renew`, `/api/loans` and `https://example.com/a`")
        self.assertEqual(adr.lint(self.dir), [])

    def test_the_template_has_each_section_and_is_not_final(self):
        text = (SKILL / "templates/adr.md").read_text().split("````markdown\n")[1].split("````")[0]
        self.reset()
        self.put("docs/adr/0004-use-x.md", text)
        found = [f for f in adr.lint(self.dir) if f.startswith("0004")]
        rules = {f.split()[2] for f in found}
        self.assertLessEqual({"NAME", "PLACEHOLDER", "DATE"}, rules)
        self.assertNotIn("SECTION", rules)

    def test_exit_codes(self):
        (self.dir / OLD).write_text("")
        self.assertEqual(self.run_adr("lint", "docs/adr")[0], 1)
        self.assertEqual(self.run_adr("lint", "src")[0], 1)
        self.assertEqual(self.run_adr("lint", "gone")[0], 2)


class FindTests(Repo):
    def test_no_adr_gives_the_default(self):
        self.assertEqual(self.run_adr("find"), (0, "FOLDER docs/adr ADRS 0 NEXT 0001 FORMAT template\n"))

    def test_the_present_adrs_give_the_next_number(self):
        shutil.copytree(ROOT / "tests/adr", self.repo / "docs/adr")
        out = self.run_adr("find")[1]
        self.assertIn("FOLDER docs/adr ADRS 3 NEXT 0004 FORMAT template", out)
        self.assertIn(f"  {OLD} [Superseded by ADR-0002] ADR-0001: Allow unlimited loans", out)

    def test_another_convention_stays(self):
        self.put(
            "Documentation/Decisions/ADR-004-Use-Redis.rst", "Use Redis\n=========\n\nStatus\n------\n\nAccepted\n"
        )
        out = self.run_adr("find")[1]
        self.assertIn("FOLDER Documentation/Decisions ADRS 1 NEXT 005 FORMAT other", out)
        self.assertIn("[Accepted] Use Redis", out)
        self.assertNotIn("CONFLICT", out)

    def test_adr_dir_and_two_folders(self):
        self.put(".adr-dir", "notes/choices\n")
        self.assertIn("FOLDER notes/choices ADRS 0 NEXT 0001", self.run_adr("find")[1])
        self.put("docs/adr/0001-use-x.md", "# 1. Use X\n\nStatus: Accepted\n")
        out = self.run_adr("find")[1]
        self.assertIn("FORMAT other\n  0001-use-x.md [Accepted] 1. Use X", out)
        self.assertIn("CONFLICT", out)


if __name__ == "__main__":
    unittest.main()

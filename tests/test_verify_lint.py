"""One good skill, and one bad case for each rule of verify_lint.py."""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "skills/spec-setup"
SCRIPT = SETUP / "scripts/verify_lint.py"
GOOD = ROOT / "tests/verify/verify-shop"
sys.path.insert(0, str(SCRIPT.parent))
import verify_lint

# rule, file, text to replace, new text, text in the finding
BAD = [
    ("NAME", "SKILL.md", "name: verify-shop", "name: shop-check", "shop-check"),
    ("NAME", "SKILL.md", "---\nname: verify-shop", "name: verify-shop", 'the name is ""'),
    ("DESCRIPTION", "SKILL.md", "description: Start", "description: Verify.\nnote: Start", "the description"),
    ("SECTION", "SKILL.md", "## Doctor", "## Health", 'no "## Doctor"'),
    ("SECTION", "features/place-order.md", "## Gotchas", "## Notes", 'no "## Gotchas"'),
    (
        "COMMAND",
        "SKILL.md",
        "```bash\n$SKILL/scripts/cleanup.sh $RUN\n```",
        "Stop the app.",
        '"## Cleanup" has no code block',
    ),
    ("READY", "SKILL.md", "**Ready:**", "Then:", "**Ready:**"),
    ("READY", "SKILL.md", "**Good:**", "Then:", "**Good:**"),
    ("FEATURES", "features/README.md", "[place-order.md](place-order.md)", "place-order", "no link to place-order.md"),
    ("LINK", "features/README.md", "(place-order.md)", "(place-order.md) [x](gone.md)", "gone.md does not exist"),
    ("PLACEHOLDER", "SKILL.md", "Needs: Docker", "Needs: <Docker, Node 22>", "<Docker, Node 22>"),
    ("PLACEHOLDER", "SKILL.md", "Needs: Docker", "Needs: TODO", "TODO"),
    ("KILL", "SKILL.md", "$SKILL/scripts/cleanup.sh $RUN\n```\n\nIt", "pkill node\n```\n\nIt", "pkill"),
    ("HELPER", "SKILL.md", "scripts/cleanup.sh", "scripts/stop", "scripts/cleanup.sh has no call"),
]


class VerifyLintTests(unittest.TestCase):
    def copy(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(shutil.copytree(GOOD, Path(tmp.name) / GOOD.name))

    def test_the_good_skill_has_no_finding(self):
        self.assertEqual(verify_lint.lint(GOOD), [])

    def test_each_rule_reports_its_bad_case(self):
        for rule, file, old, new, message in BAD:
            with self.subTest(f"{rule} {message}"):
                folder = self.copy()
                p = folder / file
                self.assertIn(old, p.read_text())
                p.write_text(p.read_text().replace(old, new))
                self.assertTrue(
                    [f for f in verify_lint.lint(folder) if f" error {rule} " in f and message in f],
                    verify_lint.lint(folder),
                )

    def test_table_has_each_rule_of_the_script(self):
        self.assertEqual(set(re.findall(r'"([A-Z]{4,})",\s+(?:f?["\'])', SCRIPT.read_text())), {b[0] for b in BAD})

    def test_absent_files(self):
        folder = self.copy()
        shutil.rmtree(folder / "features")
        self.assertEqual(sum(" FEATURES " in f for f in verify_lint.lint(folder)), 2)
        (folder / "SKILL.md").unlink()
        self.assertIn("has no SKILL.md", verify_lint.lint(folder)[0])

    def test_a_script_must_be_executable(self):
        folder = self.copy()
        (folder / "scripts/launch.sh").chmod(0o644)
        self.assertIn("chmod +x scripts/launch.sh", " ".join(verify_lint.lint(folder)))

    def test_commands_and_html_are_not_placeholders(self):
        folder = self.copy()
        p = folder / "SKILL.md"
        p.write_text(
            p.read_text()
            + '\n`psql < seed.sql > out.txt`, `<button type="submit">` and `<case>` are not placeholders.\n'
        )
        self.assertEqual(verify_lint.lint(folder), [])

    def test_the_templates_have_each_section_and_are_not_final(self):
        skill, feature = ((SETUP / "templates" / f"verify-{n}.md").read_text() for n in ("skill", "feature"))
        for text, names in ((skill, verify_lint.SECTIONS), (feature, verify_lint.FEATURE_SECTIONS)):
            for name in names:
                self.assertIn(f"\n## {name}\n", text)
        folder = self.copy()
        (folder / "SKILL.md").write_text(re.findall(r"````markdown\n(.*?)````", skill, re.DOTALL)[0])
        rules = {f.split()[2] for f in verify_lint.lint(folder)}
        self.assertLessEqual({"NAME", "PLACEHOLDER"}, rules)
        self.assertNotIn("SECTION", rules)

    def test_exit_codes(self):
        run = lambda p: subprocess.run(
            [sys.executable, str(SCRIPT), str(p)], capture_output=True, text=True, check=False
        )
        self.assertEqual((run(GOOD).returncode, run(GOOD).stdout), (0, "errors=0\n"))
        self.assertEqual(run(ROOT / "tests").returncode, 1)


if __name__ == "__main__":
    unittest.main()

"""Checks the design principles: one router in templates/design.md, and files that do not know each other."""

import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
FLOW = SKILLS / "spec"
MAX_LINES = 80
OTHERS = ("tech-stack", "design-approaches", "database-design", "design-patterns", "security", "devsecops")


def named(skills):
    """A pattern for the names. "security" is also a normal word, so it counts only as `security` or as its path."""
    return "|".join("`/?security`|security/SKILL" if skill == "security" else skill for skill in skills)


def router(text):
    """The rows of the signal table: (file, the sections that get the result)."""
    part = re.findall(r"^## Principles\n(.*?)(?=^## )", text, re.DOTALL | re.MULTILINE)[0]
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in part.splitlines() if line.startswith("|")][2:]
    return [(re.findall(r"`([^`]+)`", file)[0], goes) for _, file, goes in rows]


class PrinciplesTest(unittest.TestCase):
    def setUp(self):
        self.files = {p.name: p.read_text(encoding="utf-8") for p in (FLOW / "principles").glob("*.md")}
        self.template = (FLOW / "templates" / "design.md").read_text(encoding="utf-8")
        self.rows = router(self.template)

    def test_router_has_each_file_one_time(self):
        self.assertEqual(
            sorted(f for f, _ in self.rows),
            sorted([f"spec/principles/{name}" for name in self.files] + [f"{skill}/SKILL.md" for skill in OTHERS]),
        )
        self.assertTrue(all((SKILLS / f).is_file() for f, _ in self.rows))

    def test_result_goes_into_a_section_of_the_template(self):
        for file, goes in self.rows:
            for name in goes.split(", "):
                if name != "a test case":
                    self.assertIn(name, self.template.split("````markdown")[1], file)

    def test_files_are_small_and_have_rules(self):
        for name, text in self.files.items():
            self.assertLessEqual(len(text.splitlines()), MAX_LINES, name)
            self.assertIn("\n## Rules\n", text, name)

    def test_files_know_no_other_file_and_no_phase(self):
        words = (
            rf"\.md\b|\]\(|{named(OTHERS)}|principles/|sdd:|spec skill|\.specs|\bOPEN\b|\bSTANDARDS\b|\bTC-|\bgate\b"
        )
        headings = {n for _, goes in self.rows for n in goes.split(", ")} - {"a test case", "Seams"}
        for name, text in self.files.items():
            self.assertNotRegex(text, words, name)
            for heading in headings:
                self.assertNotIn(heading, text, name)

    def test_each_other_skill_knows_no_skill(self):
        for skill in OTHERS:
            names = named(o for o in OTHERS if o != skill)
            for path in (SKILLS / skill).rglob("*.md"):
                with self.subTest(file=path.relative_to(SKILLS).as_posix()):
                    text = path.read_text(encoding="utf-8")
                    self.assertNotRegex(text, rf"sdd:|spec skill|\bspec-\w+|\.specs|principles/|\bTOOL\b|{names}")

    def test_each_platform_has_its_libraries_and_its_design_approaches(self):
        """A new app needs both, and only the spec skill reads both. Infrastructure is no platform."""
        folders = {"python": "backend", "apple": "frontend/swift", "android": "frontend/kotlin"}  # else its own name
        root = SKILLS / "design-approaches/references"
        tables = [p.stem for p in (SKILLS / "tech-stack/references").glob("*.md") if p.stem != "infrastructure"]
        found = [p for p in root.rglob("*") if p.is_dir() and p.name != "frontend"]
        self.assertEqual({root / folders.get(t, f"frontend/{t}") for t in tables}, set(found))

    def test_the_phase_uses_the_skill_and_keeps_the_question(self):
        text = (FLOW / "phases/design-approach.md").read_text(encoding="utf-8")
        skill = (SKILLS / "design-approaches/SKILL.md").read_text(encoding="utf-8")
        before = text.split("## 3. Ask")[0]
        for section in ("Prepare the options", "Show each option"):
            self.assertIn(f'"{section}"', before)
            self.assertIn(f"\n## {section}\n", skill)
        self.assertIn("No `APPROACHES` line", before)
        self.assertIn("show them before you ask", before)


if __name__ == "__main__":
    unittest.main()

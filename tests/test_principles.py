"""Checks the design principles: one router in templates/design.md, and files that do not know each other."""

import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
FLOW = SKILLS / "spec"
MAX_LINES = 40


def router(text):
    """The rows of the signal table: (file, the sections that get the result)."""
    part = re.findall(r"^## Principles\n(.*?)(?=^````)", text, re.DOTALL | re.MULTILINE)[0]
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in part.splitlines() if line.startswith("|")][2:]
    return [(file.strip("`"), goes) for _, file, goes in rows]


class PrinciplesTest(unittest.TestCase):
    def setUp(self):
        self.files = {p.name: p.read_text(encoding="utf-8") for p in (FLOW / "principles").glob("*.md")}
        self.template = (FLOW / "templates" / "design.md").read_text(encoding="utf-8")
        self.rows = router(self.template)

    def test_router_has_each_file_one_time(self):
        self.assertEqual(
            sorted(f for f, _ in self.rows),
            sorted([f"spec/principles/{name}" for name in self.files] + ["design-patterns/SKILL.md"]),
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
        words = r"\.md\b|\]\(|design-patterns|principles/|sdd:|spec skill|\.specs|\bOPEN\b|\bSTANDARDS\b|\bTC-|\bgate\b"
        headings = {n for _, goes in self.rows for n in goes.split(", ")} - {"a test case", "Seams"}
        for name, text in self.files.items():
            self.assertNotRegex(text, words, name)
            for heading in headings:
                self.assertNotIn(heading, text, name)

    def test_design_patterns_does_not_know_the_spec_skill(self):
        for path in (SKILLS / "design-patterns").rglob("*.md"):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"sdd:|spec skill|\.specs|principles/", path.name)


if __name__ == "__main__":
    unittest.main()

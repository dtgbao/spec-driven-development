"""Checks the design principles: one router in templates/design.md, and files that do not know each other."""

import re
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stack_check

SKILLS = Path(__file__).resolve().parent.parent / "skills"
FLOW = SKILLS / "spec"
MAX_LINES = 40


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
            sorted(
                [f"spec/principles/{name}" for name in self.files]
                + ["database-design/SKILL.md", "design-patterns/SKILL.md"]
            ),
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
        words = r"\.md\b|\]\(|design-patterns|database-design|principles/|sdd:|spec skill|\.specs|\bOPEN\b|\bSTANDARDS\b|\bTC-|\bgate\b"
        headings = {n for _, goes in self.rows for n in goes.split(", ")} - {"a test case", "Seams"}
        for name, text in self.files.items():
            self.assertNotRegex(text, words, name)
            for heading in headings:
                self.assertNotIn(heading, text, name)

    def test_the_other_skills_do_not_know_the_spec_skill(self):
        for skill in ("design-patterns", "database-design"):
            for path in (SKILLS / skill).rglob("*.md"):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"sdd:|spec skill|\.specs|principles/", path.name)


class StackTables(unittest.TestCase):
    """One table for each platform. tests/stack_check.py checks the libraries on their registries."""

    def setUp(self):
        self.tables = {p.stem: p.read_text(encoding="utf-8") for p in stack_check.TABLES.glob("*.md")}

    def test_the_index_names_each_table(self):
        index = (FLOW / "principles/stack.md").read_text(encoding="utf-8").split("## Tables")[1].split("## Signs")[0]
        names = [n for l in index.splitlines() if l.startswith("| ") for n in re.findall(r"`([\w-]+)`", l)]
        self.assertEqual(sorted(names), sorted(self.tables))
        self.assertEqual(sorted(stack_check.PACKAGES), sorted(self.tables))

    def test_each_table_has_its_date_and_a_default_for_each_need(self):
        for name, text in self.tables.items():
            with self.subTest(table=name):
                date.fromisoformat(re.findall(r"(?m)^Checked: (\S+)$", text)[0])
                self.assertLessEqual(len(text.splitlines()), MAX_LINES)
                for need, options in stack_check.rows(name):
                    self.assertLessEqual(len(options), 4 if need.startswith("State of the whole app") else 3, need)
                    self.assertIn("**", " ".join(options), need)

    def test_the_check_script_knows_each_option(self):
        for name in self.tables:
            for need, options in stack_check.rows(name):
                for option in options:
                    known = stack_check.package(name, option) or any(p in option for p in stack_check.PLATFORM)
                    self.assertTrue(known, f"{name}, {need}: {option}")

    def test_each_table_has_its_layouts(self):
        """Two or three known layouts, with one default first. Each one names its folders."""
        for name in stack_check.PACKAGES:
            text = (stack_check.TABLES / f"{name}.md").read_text(encoding="utf-8")
            layouts = [l for l in text.split("## Layouts\n")[1].splitlines() if l]
            with self.subTest(name=name):
                self.assertIn(len(layouts), (2, 3))
                self.assertEqual([l.startswith("- **") for l in layouts], [True] + [False] * (len(layouts) - 1))
                self.assertTrue(all(l.count("/`") >= 2 for l in layouts))

    def test_the_check_script_has_no_other_package(self):
        for name, packages in stack_check.PACKAGES.items():
            for library in packages:
                self.assertIn(library, self.tables[name], name)

    def test_the_order_of_a_row(self):
        use: dict[str, int | None] = {"npm:zustand": 1, "npm:@reduxjs/toolkit": 2, "npm:jotai": None}
        self.assertEqual(len(stack_check.order("react", use)), 1)
        use["npm:zustand"] = 3
        self.assertEqual(stack_check.order("react", use), [])


if __name__ == "__main__":
    unittest.main()

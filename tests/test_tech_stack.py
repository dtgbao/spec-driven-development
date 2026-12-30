"""Checks the tech-stack skill: its index and one table for each platform. tests/stack_check.py checks the registries."""

import re
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stack_check

SKILL = Path(__file__).resolve().parent.parent / "skills" / "tech-stack"
MAX_LINES = 40


class TechStackSkill(unittest.TestCase):
    """The skill works alone: its description says when to use it, and its index has each file."""

    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_frontmatter(self):
        name, description = re.findall(r'\A---\nname: (.+)\ndescription: "([^"]+)"\n---\n', self.text)[0]
        self.assertEqual(name, SKILL.name)
        self.assertLessEqual(len(description), 1024)
        self.assertRegex(description, r"Use when .+ Use also when .+ Not for ")

    def test_each_path_exists(self):
        paths = re.findall(r"`(references/[^`]+)`", self.text)
        self.assertTrue(paths)
        self.assertEqual([p for p in paths if not (SKILL / p).is_file()], [])

    def test_it_has_the_steps_the_rules_and_the_signs(self):
        parts = ["Select a library", "Rules", "Tables", "Signs that a part no longer fits"]
        self.assertEqual(re.findall(r"(?m)^## (.+)$", self.text), parts)


class StackTables(unittest.TestCase):
    """One table for each platform. tests/stack_check.py checks the libraries on their registries."""

    def setUp(self):
        self.tables = {p.stem: p.read_text(encoding="utf-8") for p in stack_check.TABLES.glob("*.md")}

    def test_the_index_names_each_table(self):
        names = re.findall(r"`references/([\w-]+)\.md`", (SKILL / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(sorted(names), sorted(self.tables))
        self.assertEqual(sorted(stack_check.PACKAGES), sorted([*self.tables, "scanners"]))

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

    def test_the_check_script_has_no_other_package(self):
        for name, text in self.tables.items():
            for library in stack_check.PACKAGES[name]:
                self.assertIn(library, text, name)

    def test_the_order_of_a_row(self):
        use: dict[str, int | None] = {"npm:zustand": 1, "npm:@reduxjs/toolkit": 2, "npm:jotai": None}
        self.assertEqual(len(stack_check.order("react", use)), 1)
        use["npm:zustand"] = 3
        self.assertEqual(stack_check.order("react", use), [])


if __name__ == "__main__":
    unittest.main()

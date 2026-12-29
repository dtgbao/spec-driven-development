"""Checks the spec-system skill: its template and its good example have the same parts. No script reads a system design."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/spec-system"
EXAMPLES = sorted((ROOT / "tests/system").glob("*.md"))
MAX_LINES = 200


def parts(text: str) -> list[str]:
    return re.findall(r"(?m)^## (.+)$", text)


def money(line: str, cell: int) -> float:
    return float(line.strip("| ").split(" | ")[cell].replace("*", "").split(" = ")[-1])


class SystemSkill(unittest.TestCase):
    def setUp(self):
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.guide, self.form = (SKILL / "templates/system.md").read_text(encoding="utf-8").split("````markdown\n")

    def test_the_description_says_when(self):
        name, description = re.findall(r"\A---\nname: (.+)\ndescription: (.+)\n", self.skill)[0]
        self.assertEqual(name, SKILL.name)
        self.assertLessEqual(len(description), 1024)
        self.assertRegex(description, r"Use when .+ Not for ")

    def test_the_guide_has_each_part_of_the_form(self):
        self.assertEqual(re.findall(r"(?m)^\| ([A-Z][\w ]+) \|", self.guide)[1:], parts(self.form))

    def test_the_arena_names_only_real_sections_and_its_agent(self):
        arena = (SKILL / "references/arena.md").read_text(encoding="utf-8")
        titles = " ".join(re.findall(r"(?m)^## (.+)$", self.skill))
        for name in ("Step 1", "Step 2", "Step 3", "Write the document"):
            self.assertIn(f'"{name}"', arena)
            self.assertIn(name, titles)
        self.assertIn("`references/arena.md`", self.skill)
        agent = (ROOT / "agents/spec-architect.md").read_text(encoding="utf-8")
        self.assertRegex(agent, r"\A---\nname: spec-architect\n(.+\n)*model: opus\neffort: high\n")
        for line in ("BRIEF", "PRIORITY", "OUT"):
            self.assertRegex(arena, rf"(?m)^{line} docs/|^{line} <")
            self.assertIn(f"- `{line}`:", agent)

    def test_the_example_has_the_parts(self):
        self.assertTrue(EXAMPLES)
        for path in EXAMPLES:
            with self.subTest(example=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertLessEqual(len(text.splitlines()), MAX_LINES)
                self.assertEqual(parts(text), [p for p in parts(self.form) if p != "Path from Today"])
                self.assertNotRegex(re.sub(r"```.*?```", "", text, flags=re.DOTALL), r"<[a-zA-Z]")

    def test_the_total_of_the_example_is_the_sum(self):
        text = (ROOT / "tests/system/ticket-sales.md").read_text(encoding="utf-8")
        table = text.split("## Resources and Cost")[1].split("\n## ")[0]
        rows = [l for l in table.splitlines() if l.startswith("| ")][1:]
        for cell in (2, 3):
            self.assertAlmostEqual(sum(money(r, cell) for r in rows[:-1]), money(rows[-1], cell), places=2)


if __name__ == "__main__":
    unittest.main()

"""Checks the form of the devsecops skill. tests/stack_check.py checks its scanners on GitHub."""

import re
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stack_check

SKILL = Path(__file__).resolve().parent.parent / "skills" / "devsecops"
MAX_LINES = 190
PINNED = re.compile(r"uses: [\w./-]+@[0-9a-f]{40} # v[\d.]+$")


def problems(text: str) -> list[str]:
    """Each rule of the form that a topic file breaks."""
    found = []
    if not re.match(r"# .+\n\n\w.+\n", text):
        found.append("title")
    parts = text.split("\n## ")[1:]
    if not parts or not parts[-1].startswith("Also\n\n- "):
        found.append("also")
    for part in parts[:-1]:
        if not re.match(r".+\n\n[\w`]", part):
            found.append("no reason")
        examples = r"(?s)\*\*Incorrect \(.+?\):\*\*\n\n```\w+\n.+?```\n+\*\*Correct \(.+?\):\*\*\n\n```\w+\n.+?```\n"
        if not re.search(examples, part) or "\n**Prove it:** " not in part:
            found.append("examples")
        if not re.search(r"\nReference: \[[^\]]+\]\(https://[^)]+\)\n*$", part):
            found.append("reference")
        good = part.split("**Correct (")[-1].split("```")[1]
        if any(not PINNED.search(l) for l in good.splitlines() if "uses: " in l):
            found.append("not fixed")
    if len(text.splitlines()) > MAX_LINES:
        found.append("too long")
    return found


class DevSecOpsTest(unittest.TestCase):
    def setUp(self):
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.topics = {p.stem: p.read_text(encoding="utf-8") for p in (SKILL / "references").glob("*.md")}
        self.scanners = self.topics["scanners"]

    def test_frontmatter(self):
        name, description = re.findall(r'\A---\nname: (.+)\ndescription: "([^"]+)"\n---\n', self.skill)[0]
        self.assertEqual(name, SKILL.name)
        self.assertLessEqual(len(description), 600)
        self.assertRegex(description, r"Use when .+ Use also when .+ Not for ")

    def test_the_index_names_each_topic(self):
        names = re.findall(r"(?m)^\| .+ \| `references/([\w-]+)\.md` \|$", self.skill)
        self.assertEqual(sorted(names), sorted(self.topics))

    def test_topic_files(self):
        for name, text in self.topics.items():
            if name != "scanners":
                with self.subTest(topic=name):
                    self.assertEqual(problems(text), [])

    def test_each_break_gives_its_problem(self):
        good = self.topics["pipeline"]
        fixed = "@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1"
        for old, new, problem in [
            ("# Pipeline\n\nA", "# Pipeline\n\n- A", "title"),
            ("## Also", "## More", "also"),
            ("A tag is a name", "**Tag**: it is a name", "no reason"),
            ("**Correct (the full commit", "**Good (the full commit", "examples"),
            ("**Prove it:**", "Test:", "examples"),
            ("Reference: [", "Source: [", "reference"),
            (fixed, "@v7", "not fixed"),
            ("## Also", "\n" * MAX_LINES + "## Also", "too long"),
        ]:
            with self.subTest(problem=problem, old=old):
                self.assertIn(old, good)
                self.assertIn(problem, problems(good.replace(old, new)))

    def test_the_table_of_scanners(self):
        """The same rules as the tables of tech-stack. This one has 4 options for the scanner of the packages."""
        date.fromisoformat(re.findall(r"(?m)^Checked: (\S+)$", self.scanners)[0])
        rows = stack_check.rows("scanners")
        self.assertEqual(len(rows), 6)
        for need, options in rows:
            self.assertLessEqual(len(options), 4, need)
            self.assertEqual(sum("**" in option for option in options), 1, need)
            for option in options:
                self.assertTrue(stack_check.package("scanners", option), f"{need}: {option}")
        for scanner in stack_check.PACKAGES["scanners"]:
            self.assertIn(scanner, self.scanners)


if __name__ == "__main__":
    unittest.main()

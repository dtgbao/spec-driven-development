"""Checks the form of the app-security skill. tests/security_check.py runs the attacks on its examples."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import security_check

SKILL = Path(__file__).resolve().parent.parent / "skills" / "app-security"
MAX_LINES = 180
OFFICIAL = (
    "https://cheatsheetseries.owasp.org/",
    "https://owasp.org/",
    "https://top10.owasp.org/",
    "https://genai.owasp.org/",
    "https://www.rfc-editor.org/",
    "https://docs.python.org/",
    "https://docs.github.com/",
)


def problems(text: str) -> list[str]:
    """Each rule of the form that a topic file breaks."""
    found = []
    if not re.match(r"# .+\n\n\w.+\n", text):
        found.append("title")
    parts = text.split("\n## ")[1:]
    if not parts or not parts[-1].startswith("Also\n\n- "):
        found.append("also")
    for part in parts[:-1]:
        if not re.match(r".+\n\n\w", part):
            found.append("no reason")
        order = re.findall(r"(?m)^(?:\*\*(Incorrect|Correct) \(.+\):\*\*|```(\w+)|\*\*(Prove it):\*\* .+)$", part)
        wanted = ["Incorrect", "python", "Correct", "python", "typescript", "Prove it"]
        if ["".join(found) for found in order] != wanted:
            found.append("examples")
        link = re.search(r"\nReference: \[[^\]]+\]\(([^)]+)\)\n*$", part)
        if not link or not link[1].startswith(OFFICIAL):
            found.append("reference")
    if len(text.splitlines()) > MAX_LINES:
        found.append("too long")
    return found


class AppSecurityTest(unittest.TestCase):
    def setUp(self):
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.topics = {p.stem: p.read_text(encoding="utf-8") for p in (SKILL / "references").glob("*.md")}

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
            with self.subTest(topic=name):
                self.assertEqual(problems(text), [])

    def test_each_break_gives_its_problem(self):
        good = self.topics["injection"]
        for old, new, problem in [
            ("# Injection\n\nText", "# Injection\n\n- Text", "title"),
            ("## Also", "## More", "also"),
            ("A person closes the string", "**Bad**: a person closes the string", "no reason"),
            ("**Correct (the text is always a value):**", "Correct:", "examples"),
            ("```typescript", "```ts", "examples"),
            ("**Prove it:**", "Test:", "examples"),
            ("https://cheatsheetseries.owasp.org/", "https://example.com/", "reference"),
            ("## Also", "\n" * MAX_LINES + "## Also", "too long"),
        ]:
            with self.subTest(problem=problem, old=old):
                self.assertIn(old, good)
                self.assertIn(problem, problems(good.replace(old, new, 1)))

    def test_each_rule_has_an_attack(self):
        rules = {e.rule for topic in self.topics for e in security_check.examples(topic)}
        self.assertEqual(rules, set(security_check.ATTACKS))
        self.assertEqual(sum(len(security_check.examples(t)) for t in self.topics), 3 * len(rules))


if __name__ == "__main__":
    unittest.main()

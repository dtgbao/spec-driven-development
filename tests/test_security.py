"""Checks the form of the security skill. No test runs its code blocks: look up a changed block in the official docs."""

import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "security"
MAX_CODE = 12
MAX_LINES = 160


def scope(text: str) -> str:
    """The words of the line that says when to read a topic."""
    found = re.findall(r"(?m)^Read this for: (.+)\.$", text)
    return found[0] if len(found) == 1 else ""


def problems(text: str) -> list[str]:
    """Each rule of the form that a topic file breaks."""
    found = []
    if not re.match(r"# .+\n\nRead this for: .+\.\nSee also: .+\.\n\n\S", text):
        found.append("head")
    parts = text.split("\n## ")[1:]
    if len(parts) < 2 or not parts[-1].startswith("Verify\n\n- "):
        found.append("verify")
    if any(not re.search(r"(?m)^(- |\d+\. |\w)", part.partition("\n")[2]) for part in parts):
        found.append("empty")
    if any(len(code.splitlines()) > MAX_CODE for code in re.findall(r"(?ms)^```\w+\n(.*?)^```$", text)):
        found.append("long code")
    if len(text.splitlines()) > MAX_LINES:
        found.append("too long")
    return found


class SecurityTest(unittest.TestCase):
    def setUp(self):
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.topics = {p.stem: p.read_text(encoding="utf-8") for p in (SKILL / "references").glob("*.md")}

    def test_frontmatter(self):
        name, description = re.findall(r'\A---\nname: (.+)\ndescription: "([^"]+)"\n---\n', self.skill)[0]
        self.assertEqual(name, SKILL.name)
        self.assertLessEqual(len(description), 600)
        self.assertRegex(description, r"Use when .+ Use also when .+ Not for ")

    def test_the_index_has_each_topic_with_its_words(self):
        rows = re.findall(r"(?m)^\| (.+) \| `references/([\w-]+)\.md` \|$", self.skill)
        self.assertEqual(
            sorted((name, words.lower()) for words, name in rows),
            sorted((name, scope(text).lower()) for name, text in self.topics.items()),
        )

    def test_topic_files(self):
        for name, text in self.topics.items():
            with self.subTest(topic=name):
                self.assertEqual(problems(text), [])

    def test_each_link_has_its_file(self):
        for name, text in self.topics.items():
            also = re.findall(r"(?m)^See also: (.+)$", text)[0]
            names = {n for n in re.findall(r"`([\w-]+)`", also)}
            names |= set(re.findall(r"\]\(([\w-]+)\.md\)", text))
            with self.subTest(topic=name):
                self.assertLessEqual(names, set(self.topics) - {name})

    def test_the_report_is_a_file_of_its_own(self):
        self.assertIn("(templates/report.md)", self.skill)
        report = (SKILL / "templates" / "report.md").read_text(encoding="utf-8")
        for field in ("Issue", "Location", "Severity", "Status", "Action", "Residual risk"):
            self.assertIn(f"- **{field}**: [", report)

    def test_the_source_has_its_credit(self):
        text = (SKILL / "LICENSE").read_text(encoding="utf-8")
        for part in ("Project CodeGuard", "https://creativecommons.org/licenses/by/4.0/", "Changes:"):
            self.assertIn(part, text)

    def test_each_break_gives_its_problem(self):
        good = self.topics["session-management-and-cookies"]
        for old, new, problem in [
            ("Read this for: ", "For: ", "head"),
            ("See also: ", "Also: ", "head"),
            ("## Verify", "## Tests", "verify"),
            ("## Verify", "## Empty\n\n## Verify", "empty"),
            ("Set-Cookie: ", "\n" * MAX_CODE + "Set-Cookie: ", "long code"),
            ("## Verify", "\n" * MAX_LINES + "## Verify", "too long"),
        ]:
            with self.subTest(problem=problem, old=old):
                self.assertIn(old, good)
                self.assertIn(problem, problems(good.replace(old, new, 1)))


if __name__ == "__main__":
    unittest.main()

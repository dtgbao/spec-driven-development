"""Checks the design-patterns skill: the pattern files, their impact levels and the tables of SKILL.md."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "design-patterns"
LEVELS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
CATEGORIES = {"creational": 5, "structural": 7, "behavioral": 10}
KEYS = ["title", "category", "impact", "popularity", "complexity", "tags"]
HEADINGS = [
    "What problems does it solve?",
    "When to use it?",
    "How to use it?",
    "Pseudocode",
    "Pros and cons",
    "Relations with other patterns",
    "References",
]


def impact(popularity, complexity):
    if popularity == 3:
        return "CRITICAL" if complexity == 1 else "HIGH"
    return {2: "MEDIUM", 1: "LOW"}[popularity]


def front(text):
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    return dict(line.split(": ", 1) for line in match.group(1).splitlines()) if match else {}


def section(text, heading):
    return re.findall(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.DOTALL | re.MULTILINE)[0]


def table(text):
    rows = [line for line in text.splitlines() if line.startswith("|")][2:]
    return [[cell.strip() for cell in row.strip("|").split("|")] for row in rows]


class DesignPatternTest(unittest.TestCase):
    def setUp(self):
        self.files = {path.stem: path.read_text(encoding="utf-8") for path in (SKILL / "patterns").glob("*.md")}
        self.meta = {pid: front(text) for pid, text in self.files.items()}
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.short = {pid.split("-", 1)[1]: pid for pid in self.files}

    def test_pattern_files(self):
        self.assertEqual(len(self.files), sum(CATEGORIES.values()))
        for pid, text in self.files.items():
            meta = self.meta[pid]
            self.assertEqual(list(meta), KEYS, pid)
            self.assertIn(meta["category"], CATEGORIES, pid)
            self.assertTrue(pid.startswith(meta["category"] + "-"), pid)
            self.assertEqual(meta["impact"], impact(int(meta["popularity"]), int(meta["complexity"])), pid)
            self.assertIn(f"\n# {meta['title']}\n", text, pid)
            self.assertEqual(re.findall(r"^## (.+)$", text, re.MULTILINE), HEADINGS, pid)
            self.assertRegex(section(text, "Pros and cons"), r"- Pro: .+\n(- Pro: .+\n)*(- Con: .+\n)+", pid)
            self.assertIn(f"design-patterns/{pid.split('-', 1)[1]}\n", section(text, "References"), pid)

    def test_categories(self):
        counts = {name: 0 for name in CATEGORIES}
        for meta in self.meta.values():
            counts[meta["category"]] += 1
        self.assertEqual(counts, CATEGORIES)

    def test_relation_links(self):
        for pid, text in self.files.items():
            links = re.findall(r"\]\(([^)]+)\)", section(text, "Relations with other patterns"))
            self.assertTrue(links, pid)
            for link in links:
                self.assertIn(link.removesuffix(".md"), self.files, f"{pid}: {link}")
                self.assertNotEqual(link, f"{pid}.md", pid)

    def test_impact_levels_table(self):
        rows = table(section(self.skill, "Impact Levels"))
        self.assertEqual([row[1] for row in rows], LEVELS)
        self.assertEqual([row[0] for row in rows], ["1", "2", "3", "4"])
        for row in rows:
            count = sum(meta["impact"] == row[1] for meta in self.meta.values())
            self.assertEqual(int(row[3]), count, row[1])

    def test_quick_reference(self):
        quick = section(self.skill, "Quick Reference")
        heads = re.findall(r"^### (\d)\. (\w+)$", quick, re.MULTILINE)
        self.assertEqual(heads, [(str(i), level) for i, level in enumerate(LEVELS, 1)])
        seen = []
        for level, body in zip(LEVELS, re.split(r"^### .+$", quick, flags=re.MULTILINE)[1:]):
            for pid in re.findall(r"^- `([a-z-]+)` - .+$", body, re.MULTILINE):
                self.assertIn(pid, self.files, pid)
                self.assertEqual(self.meta[pid]["impact"], level, pid)
                seen.append(pid)
        self.assertEqual(sorted(seen), sorted(self.files))

    def test_problem_signals(self):
        rows = table(section(self.skill, "Problem Signals"))
        order = [LEVELS.index(row[0]) for row in rows]
        self.assertEqual(order, sorted(order))
        first = set()
        for level, signal, candidates in rows:
            names = [name.strip() for name in candidates.split(",")]
            for name in names:
                self.assertIn(name, self.short, f"{signal}: {name}")
            self.assertEqual(self.meta[self.short[names[0]]]["impact"], level, signal)
            first.add(names[0])
        self.assertEqual(first, set(self.short))


if __name__ == "__main__":
    unittest.main()

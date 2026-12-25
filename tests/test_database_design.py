"""Checks the form of the database-design skill. tests/sql_check.py runs its SQL on the real engines."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sql_check

SKILL = Path(__file__).resolve().parent.parent / "skills" / "database-design"
DOCS = {
    "mysql": "https://dev.mysql.com/doc/refman/8.4/en/",
    "sqlserver": "https://learn.microsoft.com/en-us/sql/",
    "oracle": "https://docs.oracle.com/en/database/oracle/oracle-database/26/",
}
IMPACTS = ["CRITICAL", "HIGH", "MEDIUM-HIGH", "MEDIUM", "LOW-MEDIUM", "LOW"]
# The Postgres file has the name of a feature of Postgres
RENAMED = {
    "monitor-pg-stat-statements": "monitor-query-statistics",
    "monitor-vacuum-analyze": "monitor-table-statistics",
    "advanced-jsonb-indexing": "advanced-json-indexing",
}
MAX_LINES = 80


def problems(engine: str, text: str) -> list[str]:
    """Each rule of the form that a rule file breaks."""
    found = []
    head = re.match(r"---\ntitle: (.+)\nimpact: (.+)\nimpactDescription: .+\ntags: .+\n---\n\n## (.+)\n\n(.+)\n", text)
    if not head:
        return ["frontmatter"]
    if head[1] != head[3]:
        found.append("title")
    if head[2] not in IMPACTS:
        found.append("impact")
    if head[4].startswith("**"):
        found.append("no reason")
    if not re.search(r"(?s)\*\*Incorrect \(.+?\):\*\*\n\n```sql\n.+?```.+\*\*Correct \(.+?\):\*\*\n\n```sql\n", text):
        found.append("examples")
    if not re.search(rf"\nReference:\s\[[^\]]+\]\({re.escape(DOCS.get(engine, 'https://'))}[^)]+\)\n*$", text):
        found.append("reference")
    if len(text.splitlines()) > MAX_LINES:
        found.append("too long")
    return found


class DatabaseDesignTest(unittest.TestCase):
    def setUp(self):
        self.rules = {
            d.name: {f.stem: f.read_text(encoding="utf-8") for f in d.glob("*.md")}
            for d in (SKILL / "references").iterdir()
        }
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def part(self, heading: str) -> str:
        return self.skill.split(f"## {heading}\n")[1].split("\n## ")[0]

    def test_the_index_names_each_engine(self):
        folders = re.findall(r"\| `references/(\w+)/` \|", self.part("How to Use"))
        self.assertEqual(sorted(folders), sorted(self.rules))
        self.assertEqual(sorted([*DOCS, "postgres"]), sorted(self.rules))
        self.assertEqual(sorted(sql_check.ENGINES), sorted(self.rules))

    def test_rule_files(self):
        for engine, files in self.rules.items():
            for name, text in files.items():
                with self.subTest(engine=engine, name=name):
                    limit = ["too long"] if engine == "postgres" else []  # the copy keeps its length
                    self.assertEqual([p for p in problems(engine, text) if p not in limit], [])

    def test_each_break_gives_its_problem(self):
        good = self.rules["mysql"]["data-upsert"]
        for old, new, problem in [
            ("impact: MEDIUM", "level: MEDIUM", "frontmatter"),
            ("\n## Use", "\n## Do not use", "title"),
            ("impact: MEDIUM", "impact: BIG", "impact"),
            ("`ON DUPLICATE KEY UPDATE` is one", "**`ON DUPLICATE KEY UPDATE`** is one", "no reason"),
            ("**Correct (", "**Good (", "examples"),
            (DOCS["mysql"], "https://example.com/", "reference"),
            ("\nReference:", "\n" * MAX_LINES + "Reference:", "too long"),
        ]:
            with self.subTest(problem=problem):
                self.assertIn(old, good)
                self.assertIn(problem, problems("mysql", good.replace(old, new)))

    def test_each_prefix_has_a_category(self):
        table = re.findall(r"\| ([A-Z-]+) \| `([a-z]+-)` \|", self.part("Rule Categories by Priority"))
        self.assertEqual(len(table), 8)
        for engine, files in self.rules.items():
            self.assertEqual({name.split("-")[0] + "-" for name in files}, {prefix for _, prefix in table}, engine)

    def test_a_missing_rule_has_its_reason(self):
        """An engine has each rule of Postgres, or SKILL.md says why not."""
        listed = set()
        for engine, names in re.findall(
            r"(?m)^\| ([\w ]+) \| (`.+?`) \|", self.part("Rules That an Engine Does Not Have")
        ):
            listed |= {(engine.lower().replace(" ", ""), name) for name in re.findall(r"`([\w-]+)`", names)}
        wanted = {RENAMED.get(name, name) for name in self.rules["postgres"]}
        missing = {(engine, name) for engine in DOCS for name in wanted - set(self.rules[engine])}
        self.assertEqual(missing, listed)
        for engine in DOCS:
            self.assertLessEqual(set(self.rules[engine]), wanted, engine)

    def test_the_skill_names_only_rules_that_exist(self):
        names = {name for files in self.rules.values() for name in files}
        prefixes = "|".join(sorted({name.split("-")[0] for name in names}))
        self.assertLessEqual(set(re.findall(rf"`((?:{prefixes})-[\w-]+)`", self.skill)), names)

    def test_the_copy_has_its_license_and_its_corrections(self):
        self.assertIn("Copyright (c) 2026 Supabase", (SKILL / "LICENSE").read_text(encoding="utf-8"))
        copy = self.rules["postgres"]
        self.assertIn("default uuidv7()", copy["schema-primary-keys"])
        self.assertIn("to authenticated;", copy["security-rls-performance"])
        self.assertNotIn("from PUBLIC, anon, authenticated", copy["security-rls-performance"])
        self.assertNotIn("locks table", copy["schema-partitioning"])
        self.assertIn("max_prepared_statements", copy["conn-prepared-statements"])

    def test_a_feature_of_an_edition_is_marked(self):
        for engine, name in [
            ("oracle", "schema-partitioning"),
            ("oracle", "security-rls-basics"),
            ("oracle", "schema-constraints"),
            ("oracle", "monitor-query-statistics"),
            ("sqlserver", "schema-constraints"),
        ]:
            self.assertIn("**Edition**", self.rules[engine][name], f"{engine}: {name}")

    def test_an_engine_with_no_folder_has_its_steps(self):
        part = self.part("An Engine With No Folder")
        self.assertIn("SQLite", part)
        self.assertIn("Do not use the answer of another engine", part)


if __name__ == "__main__":
    unittest.main()

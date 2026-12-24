"""Tests for steering.py: detect on small repositories, and one bad case for each lint rule."""

import ast
import contextlib
import gzip
import http.client
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/spec-steering/scripts/steering.py"
ONE_LINE = ast.unparse(ast.parse(SCRIPT.read_text(encoding="utf-8")))  # each call on one line
GOOD = ROOT / "tests/standards/coding-standards"
APP = ROOT / "evals/fixtures/lending"
sys.path.insert(0, str(SCRIPT.parent))
import steering

S, C, T = "SKILL.md", "references/code-conventions.md", "references/testing-standards.md"
# rule, severity, file, text to replace, new text, subject text in the message
BAD = [
    ("FRONTMATTER", "error", S, "name: coding-standards", "name: standards", "name: coding-standards"),
    (
        "FRONTMATTER",
        "error",
        S,
        "name: coding-standards",
        "name: coding-standard",
        "Rename the folder coding-standard/",
    ),
    (
        "FRONTMATTER",
        "error",
        S,
        "description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.",
        "description:",
        "description",
    ),
    ("SIZE", "error", S, "## When to Apply", "-\n" * 500 + "## When to Apply", "500 lines"),
    ("SIZE", "warning", T, "## `test-public-entry`", "x" * 40_000 + "\n\n## `test-public-entry`", "40,000"),
    (
        "OPEN_SECTION",
        "warning",
        S,
        "## When to Apply",
        "## Open\n\n- Time zone: local or UTC.\n\n## When to Apply",
        "rules only",
    ),
    (
        "OPEN_SECTION",
        "warning",
        T,
        "## `test-public-entry`",
        "## Open\n\n- Coverage limit: none.\n\n## `test-public-entry`",
        "rules only",
    ),
    ("SECTION_MISSING", "error", S, "## When to Apply", "## When to Use", "When to Apply"),
    ("SECTION_MISSING", "error", S, "## How to Use", "## Use", "How to Use"),
    (
        "OLD_SECTION",
        "error",
        S,
        "## When to Apply",
        "## Tech Stack\n\n| Area | Use | Docs |\n|---|---|---|\n\n## When to Apply",
        "Tech Stack",
    ),
    (
        "OLD_SECTION",
        "error",
        S,
        "## When to Apply",
        "## Product\n\nThe loan rules of one branch.\n\n## When to Apply",
        "Product",
    ),
    (
        "OLD_SECTION",
        "error",
        S,
        "## When to Apply",
        "## Structure\n\n```\nlending/\n```\n\n## When to Apply",
        "Structure",
    ),
    (
        "WHEN_LIST",
        "error",
        S,
        (
            "Use these rules when you:\n- Add or change a module in `src/lending/`\n- Change a loan rule, an amount of money or a date\n"
            "- Add or change a test\n- Review or plan a change of the lending package"
        ),
        "Use these rules for each change.",
        "one bullet",
    ),
    ("INDEX_STALE", "error", S, "references/testing-standards.md\n```", "```", "index <folder> --write"),
    (
        "INDEX_STALE",
        "error",
        S,
        "- `test-fixed-day` - Use one constant date in each test",
        "- `test-fixed-day` - Use one date",
        "index <folder> --write",
    ),
    (
        "INDEX_STALE",
        "error",
        S,
        "| 2 | Testing standards | HIGH | `test-` | [testing-standards](references/testing-standards.md) |\n",
        "",
        "index <folder> --write",
    ),
    (
        "APPLIES_TO",
        "error",
        T,
        "Applies to: `tests/**/*.py`, or when you add or change a test\n\n",
        "",
        "between the title and the index table",
    ),
    (
        "APPLIES_TO",
        "error",
        T,
        "Applies to: `tests/**/*.py`, or when you add or change a test",
        "Applies to:",
        "is empty",
    ),
    ("GLOB", "error", T, "`tests/**/*.py`", "`/tests/**/*.py`", "absolute"),
    ("GLOB", "error", T, "`tests/**/*.py`", "`tests/[a-z/*.py`", "bracket"),
    ("GLOB_NO_MATCH", "warning", T, "`tests/**/*.py`", "`spec/**/*.rb`", "spec/**/*.rb"),
    (
        "LONG_SENTENCE",
        "error",
        T,
        "- A test of a private name breaks when the module changes inside.",
        "- A test of a private name breaks when the module changes inside, and the team then has to change each test of the module again.",
        "25 words",
    ),
    (
        "LONG_SENTENCE",
        "error",
        S,
        "- Add or change a test\n",
        "- Add or change a test at the front desk, in the back office or in the mobile van of the branch on any day of the week\n",
        "27 words",
    ),
    ("RULE_BULLET", "error", T, "- A test of a private name breaks", "A test of a private name breaks", "bullet"),
    (
        "SECRET",
        "error",
        C,
        "## `code-decimal-money`",
        'api_key = "Zk29dk3jfK2LmA"\n\n## `code-decimal-money`',
        "secret",
    ),
    ("REF_TITLE", "error", T, "# Testing standards", "Testing standards", "title"),
    ("RULE_INDEX", "error", T, "| ID | Impact | Rule |", "| Rule | Level |", "index table"),
    ("RULE_INDEX", "error", T, "| HIGH | Use one constant date in each test |", "| HIGH |", "3 cells"),
    ("RULE_INDEX", "error", T, "| `test-public-entry` | MEDIUM | Test through the package entry |\n", "", "no row"),
    (
        "RULE_INDEX",
        "error",
        T,
        "## `test-public-entry`: Test through the package entry",
        "## `test-public-entry`: Test the package",
        "the heading says",
    ),
    (
        "RULE_INDEX",
        "error",
        T,
        "| `test-public-entry` | MEDIUM |",
        "| `test-public-entry` | MEDIUM |\n| `test-no-sleep` | LOW | Wait for no clock |\n| `test-x` | MEDIUM |",
        "no section",
    ),
    ("RULE_HEADING", "error", T, "## `test-public-entry`: Test", "## Test", "rule heading"),
    ("RULE_ID", "error", T, "## `test-fixed-day`", "## `TestFixedDay`", "lowercase"),
    ("RULE_ID", "error", T, "## `test-public-entry`", "## `unit-public-entry`", 'start with "test-"'),
    ("RULE_ID", "error", T, "## `test-public-entry`", "## `code-loan-error`", "unique"),
    ("RULE_ID", "error", T, "## `test-fixed-day`", "## `code-fixed-day`", "also the prefix"),
    ("RULE_IMPACT", "error", T, "| `test-fixed-day` | HIGH |", "| `test-fixed-day` | URGENT |", "one of"),
    (
        "RULE_IMPACT",
        "error",
        T,
        "Use one constant date in each test (HIGH)",
        "Use one constant date in each test",
        "level at the end",
    ),
    (
        "RULE_IMPACT",
        "error",
        T,
        "Use one constant date in each test (HIGH)",
        "Use one constant date in each test (URGENT)",
        "one of",
    ),
    (
        "RULE_IMPACT",
        "error",
        T,
        "Use one constant date in each test (HIGH)",
        "Use one constant date in each test (MEDIUM)",
        "the index says HIGH",
    ),
    (
        "RULE_WHY",
        "error",
        T,
        "- A test with today's date fails on some days, for example at the end of a month.\n\n",
        "",
        "what goes wrong",
    ),
    (
        "IMPACT_LINE",
        "warning",
        T,
        "- A test with today's date fails",
        "**Impact:** HIGH.\n\n- A test with today's date fails",
        "into the heading",
    ),
    ("RULE_ORDER", "error", T, "| `test-fixed-day` | HIGH |", "| `test-fixed-day` | LOW |", "CRITICAL to LOW"),
    (
        "RULE_ORDER",
        "error",
        T,
        "| `test-fixed-day` | HIGH | Use one constant date in each test |\n| `test-public-entry` | MEDIUM | Test through the package entry |",
        "| `test-public-entry` | MEDIUM | Test through the package entry |\n| `test-fixed-day` | MEDIUM | Use one constant date in each test |",
        "order of the index",
    ),
    (
        "DOC_SOURCE",
        "error",
        C,
        "https://docs.python.org/3.11/library/decimal.html#decimal.Decimal.quantize",
        "https://vercel-react-kit.surge.sh/rules",
        "surge.sh is not evidence",
    ),
    (
        "DOC_SOURCE",
        "error",
        C,
        "https://docs.python.org/3.11/library/decimal.html#decimal.Decimal.quantize",
        "http://docs.python.org/3.11/library/decimal.html",
        "not https",
    ),
    (
        "RULE_PARAGRAPH",
        "error",
        T,
        "\n\n**Incorrect (the result depends on the day of the run):**",
        "\n**Incorrect (the result depends on the day of the run):**",
        "empty line",
    ),
    (
        "EVIDENCE_LINE",
        "warning",
        T,
        "**Correct (one constant day for the file):**",
        "**Evidence:** `tests/test_loans.py:7`\n\n**Correct (one constant day for the file):**",
        "no Evidence line",
    ),
    (
        "REFERENCE_MISSING",
        "error",
        T,
        "**Correct (one constant day for the file):**",
        "See https://docs.python.org/3.11/library/datetime.html.\n\n**Correct (one constant day for the file):**",
        "not in",
    ),
    ("REFERENCE_LIST", "error", C, "- decimal, Decimal.quantize: https", "- https", "one URL"),
    ("REFERENCE_LIST", "error", C, "\n## Reference\n", "\n## Reference\n\n## `code-x-y`: X\n", "last section"),
    (
        "REFERENCE_LIST",
        "error",
        C,
        "\n- decimal, Decimal.quantize: https://docs.python.org/3.11/library/decimal.html#decimal.Decimal.quantize\n",
        "\n",
        "empty",
    ),
    (
        "TOPIC_MIXED",
        "warning",
        C,
        "\n## Reference\n",
        "\n```tsx\nconst fee = 0.5;\n```\n\n## Reference\n",
        "Python and TypeScript",
    ),
    ("RULE_EXAMPLE", "error", T, "**Correct (one constant day for the file):**", "Correct:", "Incorrect"),
    (
        "RULE_EXAMPLE",
        "error",
        T,
        "**Correct (one constant day for the file):**",
        "**Correct:**",
        "reason in parentheses",
    ),
    (
        "RULE_EXAMPLE",
        "error",
        T,
        "**Incorrect (the result depends on the day of the run):**\n\n```python",
        "**Incorrect (the result depends on the day of the run):**\n\nToday:\n\n```python",
        "code block",
    ),
]


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = steering.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


def make(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


class Reply(io.BytesIO):
    """A fake reply of urlopen."""

    def __init__(self, body: bytes, headers: dict | None = None):
        super().__init__(body)
        self.headers = headers or {}


class LintTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "coding-standards"
        shutil.copytree(GOOD, self.dir)

    def test_good_example_has_no_error_and_no_warning(self):
        self.assertEqual([str(f) for f in steering.lint(GOOD, APP)], [])

    def test_each_rule_reports_its_bad_case(self):
        for n, (rule, severity, file, old, new, subject) in enumerate(BAD):
            with self.subTest(n=n, rule=rule):
                shutil.rmtree(self.dir)
                shutil.copytree(GOOD, self.dir)
                p = self.dir / file
                text = p.read_text(encoding="utf-8")
                self.assertEqual(text.count(old), 1, f"the old text must occur once in {file}")
                p.write_text(text.replace(old, new), encoding="utf-8")
                found = [f for f in steering.lint(self.dir, APP) if f.rule == rule]
                self.assertTrue(found, f"no {rule}")
                self.assertTrue(
                    any(f.severity == severity and subject in f.message for f in found), [str(f) for f in found]
                )

    def test_table_has_each_rule_of_the_script(self):
        rules = set(re.findall(r"add\(.*?'([A-Z][A-Z_]{2,})'", ONE_LINE))
        self.assertEqual(rules, {b[0] for b in BAD})

    def test_code_fences_are_not_structure(self):
        p = self.dir / T
        p.write_text(
            p.read_text(encoding="utf-8").replace("DAY = date(2026, 3, 1)\n", "## Not a heading\n"), encoding="utf-8"
        )
        self.assertEqual(steering.lint(self.dir), [])

    def test_old_evidence_line_is_a_warning_only(self):
        p = self.dir / C
        text = p.read_text(encoding="utf-8")
        p.write_text(
            text.replace(
                "**Correct (a Decimal",
                "**Evidence:** `src/lending/loans.py:10`, https://docs.python.org/3.11/library/decimal.html\n\n**Correct (a Decimal",
                1,
            ),
            encoding="utf-8",
        )
        found = steering.lint(self.dir, APP)
        self.assertTrue(found)
        self.assertEqual({(f.rule, f.severity) for f in found}, {("EVIDENCE_LINE", "warning")})
        p.write_text(
            p.read_text(encoding="utf-8").replace(
                "\n## Reference\n", "\nSee https://docs.python.org/3.11/library/decimal.html.\n\n## Reference\n"
            ),
            encoding="utf-8",
        )
        self.assertEqual({f.rule for f in steering.lint(self.dir, APP)}, {"EVIDENCE_LINE"})

    def area_split(self, old="test-", new="be-test-"):
        """Move the testing topic into references/backend/, as a topic of one area."""
        (self.dir / "references/backend").mkdir()
        src, dst = self.dir / T, self.dir / "references/backend/testing-standards.md"
        dst.write_text(src.read_text(encoding="utf-8").replace(f"`{old}", f"`{new}"), encoding="utf-8")
        src.unlink()
        steering.write_index(self.dir)
        return dst

    def test_area_file_lints_clean(self):
        self.area_split()
        self.assertEqual(steering.lint(self.dir, APP), [])

    def test_area_id_needs_the_area_prefix(self):
        self.area_split(new="")  # `fixed-day`: only two words
        self.assertTrue(
            any(f.rule == "RULE_ID" and "<area>-<prefix>-<words>" in f.message for f in steering.lint(self.dir, APP))
        )

    def test_area_files_share_one_short_name(self):
        dst = self.area_split()
        other = dst.with_name("api.md")
        other.write_text(
            dst.read_text(encoding="utf-8").replace("`be-test-", "`back-api-").replace("# Testing standards", "# API"),
            encoding="utf-8",
        )
        steering.write_index(self.dir)
        self.assertTrue(
            any(
                f.rule == "RULE_ID" and "the prefix of the area backend/" in f.message
                for f in steering.lint(self.dir, APP)
            )
        )

    def test_index_groups_the_area_files_of_a_topic(self):
        self.area_split()
        (self.dir / "references/frontend").mkdir()
        fe = self.dir / "references/frontend/testing-standards.md"
        fe.write_text(
            (self.dir / "references/backend/testing-standards.md")
            .read_text(encoding="utf-8")
            .replace("`be-test-", "`fe-test-")
            .replace("`tests/**/*.py`", "`src/**/*.py`")
            .replace("| HIGH |", "| CRITICAL |")
            .replace("(HIGH)", "(CRITICAL)"),
            encoding="utf-8",
        )
        steering.write_index(self.dir)
        text = (self.dir / S).read_text(encoding="utf-8")
        self.assertIn(
            "| 1 | Code conventions | CRITICAL | `code-` | [code-conventions](references/code-conventions.md) |\n"
            "| 2 | Testing standards | CRITICAL | `be-test-`, `fe-test-` | [backend](references/backend/testing-standards.md), "
            "[frontend](references/frontend/testing-standards.md) |\n",
            text,
        )
        self.assertIn("### Testing standards (CRITICAL)\n\n#### Backend (HIGH)\n\nApplies to: `tests/**/*.py`", text)
        self.assertIn(
            "#### Frontend (CRITICAL)\n\nApplies to: `src/**/*.py`, or when you add or change a test\n\n- `fe-test-fixed-day` - ",
            text,
        )
        self.assertEqual(steering.lint(self.dir, APP), [])

    def test_index_moves_the_old_topics_table(self):
        s = self.dir / S
        text = s.read_text(encoding="utf-8")
        s.write_text(
            text[: text.index("## Topics")]
            + "## Topics\n\n| Topic | Read when you touch | Or when you | File |\n|---|---|---|---|\n"
            "| Code conventions | `src/**/*.py` | add a module or a function | references/code-conventions.md |\n"
            "| Testing | `tests/**/*.py` | add or change a test | references/testing-standards.md |\n\n"
            "Generated by spec-steering from commit 5c4bfcd.\n",
            encoding="utf-8",
        )
        for name in (C, T):
            p = self.dir / name
            p.write_text(re.sub(r"Applies to: .*\n\n", "", p.read_text(encoding="utf-8")), encoding="utf-8")
        self.assertEqual(
            {f.rule for f in steering.lint(self.dir, APP)}, {"INDEX_STALE", "APPLIES_TO", "SECTION_MISSING"}
        )
        code, out, _ = run("index", self.dir, "--write")
        self.assertEqual(code, 0)
        self.assertIn(f"APPLIES {C}", out)
        self.assertEqual(s.read_text(encoding="utf-8"), (GOOD / S).read_text(encoding="utf-8"))
        self.assertEqual(steering.lint(self.dir, APP), [])

    def test_index_takes_the_applies_line_of_the_quick_reference(self):
        p = self.dir / T
        good = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"Applies to: .*\n\n", "", good), encoding="utf-8")
        self.assertEqual(
            run("index", self.dir, "--write")[1].splitlines()[0], f"APPLIES {T}: the line comes from the old SKILL.md"
        )
        self.assertEqual(p.read_text(encoding="utf-8"), good)

    def test_index_keeps_the_order_of_topics_with_one_impact(self):
        p = self.dir / T
        p.write_text(
            p.read_text(encoding="utf-8").replace("| HIGH |", "| CRITICAL |").replace("(HIGH)", "(CRITICAL)"),
            encoding="utf-8",
        )
        steering.write_index(self.dir)
        self.assertIn("| 1 | Code conventions |", (self.dir / S).read_text(encoding="utf-8"))
        s = self.dir / S
        s.write_text(
            s.read_text(encoding="utf-8")
            .replace("| 1 | Code conventions |", "| 0 | Code conventions |")
            .replace(
                "| 2 | Testing standards | CRITICAL | `test-` | [testing-standards](references/testing-standards.md) |\n",
                "",
            )
            .replace(
                "| 0 | Code conventions |",
                "| 2 | Testing standards | CRITICAL | `test-` | [testing-standards](references/testing-standards.md) |\n| 1 | Code conventions |",
            ),
            encoding="utf-8",
        )
        steering.write_index(self.dir)
        self.assertIn("| 1 | Testing standards | CRITICAL |", s.read_text(encoding="utf-8"))

    def test_how_to_use_names_3_references_only(self):
        for name in ("dates", "errors"):
            t = (
                (self.dir / T)
                .read_text(encoding="utf-8")
                .replace("test-", f"{name}-")
                .replace("# Testing standards", f"# {name.capitalize()}")
            )
            (self.dir / f"references/{name}.md").write_text(t, encoding="utf-8")
        steering.write_index(self.dir)
        text = (self.dir / S).read_text(encoding="utf-8")
        block = text.split("## How to Use", 1)[1].split("```")[1].split()
        self.assertEqual(block, ["references/code-conventions.md", "references/dates.md", "references/errors.md"])
        self.assertEqual(text.count("](references/"), 4)

    def test_index_needs_an_applies_line(self):
        for name in (T, S):
            p = self.dir / name
            p.write_text(re.sub(r"Applies to: `tests.*\n\n", "", p.read_text(encoding="utf-8")), encoding="utf-8")
        code, _, err = run("index", self.dir, "--write")
        self.assertEqual(code, 2)
        self.assertIn('has no "Applies to:" line', err)
        self.assertEqual(
            run("index", GOOD)[1], "## How to Use" + (GOOD / S).read_text(encoding="utf-8").split("## How to Use", 1)[1]
        )

    def test_exit_codes_and_output(self):
        self.assertEqual(run("lint", GOOD)[0], 0)
        p = self.dir / C
        p.write_text(
            p.read_text(encoding="utf-8").replace("- decimal, Decimal.quantize: https", "- https"), encoding="utf-8"
        )
        code, out, err = run("lint", self.dir)
        self.assertEqual(code, 1)
        self.assertRegex(out, r"^references/code-conventions\.md:\d+ error REFERENCE_LIST ")
        self.assertIn("errors=1 warnings=0", err)
        self.assertEqual(json.loads(run("lint", self.dir, "--json")[1])[0]["rule"], "REFERENCE_LIST")
        self.assertEqual(run("lint", self.dir / "references")[0], 2)


class DetectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def types(self, files: dict[str, str]) -> set[str]:
        return {t["type"] for t in steering.detect(make(self.root, files))["types"]}

    def test_each_project_type(self):
        cases = {
            "backend": {"pyproject.toml": '[project]\nname = "x"\ndependencies = ["FastAPI>=0.115", "sqlalchemy"]\n'},
            "frontend": {"package.json": '{"dependencies": {"react": "19", "vite": "6"}}'},
            "desktop": {"package.json": '{"dependencies": {"react": "19"}, "devDependencies": {"electron": "33"}}'},
            "mobile": {"pubspec.yaml": "name: x\ndependencies:\n  flutter:\n    sdk: flutter\n"},
            "library": {"Cargo.toml": '[package]\nname = "x"\n\n[dependencies]\nserde = "1"\n'},
        }
        for kind, files in cases.items():
            with self.subTest(kind=kind):
                shutil.rmtree(self.root)
                self.root.mkdir()
                self.assertIn(kind, self.types(files))

    def test_more_manifests(self):
        self.assertEqual(
            self.types(
                {
                    "go.mod": "module x\n\nrequire (\n\tgithub.com/gin-gonic/gin v1.10.0\n\tgithub.com/urfave/cli/v2 v2.27.0\n)\n",
                    "api/Api.csproj": '<Project Sdk="Microsoft.NET.Sdk.Web"></Project>',
                    "android/app/build.gradle.kts": 'plugins { id("com.android.application") }',
                    "Gemfile": 'source "https://rubygems.org"\ngem "rails", "~> 8.0"\n',
                    "requirements.txt": "# deps\nflask==3.0\n-r base.txt\n",
                }
            ),
            {"backend", "mobile", "library"},
        )

    def test_web_adds_the_frontend_topics(self):
        r = steering.detect(make(self.root, {"package.json": '{"dependencies": {"next": "15"}}'}))
        self.assertEqual(list(r["topics"]), ["all", "frontend", "web"])
        self.assertIn("rendering", r["topics"]["web"])

    def test_monorepo_gives_the_path_of_each_signal(self):
        r = steering.detect(
            make(
                self.root,
                {
                    "apps/api/pyproject.toml": '[project]\nname = "api"\ndependencies = ["django"]\n',
                    "apps/web/package.json": '{"dependencies": {"nuxt": "3"}}',
                    "apps/mobile/package.json": '{"dependencies": {"expo": "52", "react-native": "0.76"}}',
                    "node_modules/electron/package.json": '{"dependencies": {"electron": "1"}}',
                    ".github/workflows/ci.yml": "on: push\n",
                    "apps/web/eslint.config.js": "export default []\n",
                    ".kiro/steering/tech.md": "# Tech\n",
                },
            )
        )
        self.assertEqual(
            {(t["type"], t["path"]) for t in r["types"]},
            {
                ("backend", "apps/api/pyproject.toml"),
                ("web", "apps/web/package.json"),
                ("mobile", "apps/mobile/package.json"),
            },
        )
        self.assertEqual(list(r["topics"]), ["all", "backend", "frontend", "web", "mobile"])
        self.assertEqual(
            {c["path"] for c in r["configs"]},
            {".github/workflows/ci.yml", "apps/web/eslint.config.js", ".kiro/steering/tech.md"},
        )

    def test_stack_versions(self):
        r = steering.detect(
            make(
                self.root,
                {
                    "web/package.json": '{"dependencies": {"next": "^15.3.0", "react": "19.1.0", "lodash": "4"}, "devDependencies": {"vitest": "3.1.2"}, "engines": {"node": ">=20"}}',
                    "web/package-lock.json": json.dumps(
                        {
                            "packages": {
                                "": {},
                                "node_modules/next": {"version": "15.3.1"},
                                "node_modules/next/node_modules/react": {"version": "18.0.0"},
                            }
                        }
                    ),
                    "api/pyproject.toml": '[project]\nname = "api"\nrequires-python = ">=3.12"\ndependencies = ["FastAPI[standard] >= 0.115 ; python_version > \'3\'", "sqlalchemy==2.0.40"]\n',
                    "api/uv.lock": '[[package]]\nname = "fastapi"\nversion = "0.115.6"\n',
                    "svc/go.mod": "module x\n\ngo 1.23\n\nrequire github.com/gin-gonic/gin v1.10.0\n",
                    "old/requirements.txt": "flask>=3.0\n",
                },
            )
        )
        self.assertEqual(
            {(s["name"], s["version"], s["path"]) for s in r["stack"]},
            {
                ("next", "15.3.1", "web/package-lock.json"),
                ("react", "19.1.0", "web/package.json"),
                ("node", ">=20", "web/package.json"),
                ("vitest", "3.1.2", "web/package.json"),
                ("sqlalchemy", "2.0.40", "api/pyproject.toml"),
                ("fastapi", "0.115.6", "api/uv.lock"),
                ("python", ">=3.12", "api/pyproject.toml"),
                ("github.com/gin-gonic/gin", "v1.10.0", "svc/go.mod"),
                ("go", "1.23", "svc/go.mod"),
                ("flask", ">=3.0", "old/requirements.txt"),
            },
        )
        _, out, _ = run("detect", self.root)
        self.assertIn("STACK next 15.3.1 web/package-lock.json\n", out)

    def test_stack_of_a_library(self):
        r = steering.detect(
            make(self.root, {"pyproject.toml": '[project]\nname = "x"\ndependencies = ["sqlalchemy==2.0.40"]\n'})
        )
        self.assertEqual(r["stack"], [{"name": "sqlalchemy", "version": "2.0.40", "path": "pyproject.toml"}])

    def test_no_app_framework_is_a_library(self):
        self.assertEqual(self.types({"package.json": '{"name": "x", "dependencies": {"lodash": "4"}}'}), {"library"})

    def test_no_manifest_gives_no_type(self):
        r = steering.detect(make(self.root, {"src/x.py": ""}))
        self.assertEqual((r["types"], list(r["topics"])), ([], ["all"]))

    def test_other_skills_and_guides(self):
        r = steering.detect(
            make(
                self.root,
                {
                    "package.json": '{"dependencies": {"vue": "3"}}',
                    ".claude/skills/review/SKILL.md": "---\n",
                    ".agents/skills/coding-standards/SKILL.md": "---\n",
                    ".github/skills/api-rules/SKILL.md": "---\n",
                    "docs/coding-guidelines.md": "# Guide\n",
                    "README.md": "# x\n",
                    "CODING_STANDARDS.md": "# Rules\n",
                },
            )
        )
        self.assertEqual(
            {(c["kind"], c["path"]) for c in r["configs"]},
            {
                ("skill", ".claude/skills/review/SKILL.md"),
                ("skill", ".github/skills/api-rules/SKILL.md"),
                ("guide", "docs/coding-guidelines.md"),
                ("guide", "README.md"),
                ("guide", "CODING_STANDARDS.md"),
            },
        )
        self.assertEqual(r["skills"], [".agents/skills/coding-standards"])

    def test_present_skill_in_any_folder(self):
        make(self.root, {".agents/skills/coding-standards/SKILL.md": "---\n"})
        self.assertEqual(steering.detect(self.root)["skills"], [".agents/skills/coding-standards"])

    def test_present_skill_with_the_old_name(self):
        make(self.root, {".claude/skills/coding-standard/SKILL.md": "---\n"})
        r = steering.detect(self.root)
        self.assertEqual(r["skills"], [".claude/skills/coding-standard"])
        self.assertEqual(r["configs"], [])

    def test_each_topic_row_has_a_prefix(self):
        rows = [r for kind in steering.topics().values() for r in kind]
        self.assertTrue(rows)
        prefixes = [r["prefix"] for r in rows]
        self.assertEqual(len(prefixes), len(set(prefixes)))
        self.assertTrue(all(re.fullmatch(r"[a-z0-9]+", p) for p in prefixes))
        self.assertEqual(set(steering.topics()), {"all", *steering.TYPES})

    def test_folder_of_each_harness(self):
        self.assertEqual(
            steering.FOLDERS,
            {
                "claude": ".claude/skills",
                "codex": ".agents/skills",
                "copilot": ".github/skills",
                "devin": ".agents/skills",
                "shared": ".agents/skills",
            },
        )
        code, out, _ = run("folder", "claude")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"^(ABSENT|PRESENT) .+/\.claude/skills/coding-standards\n")

    def test_folder_that_git_ignores(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        make(self.root, {".gitignore": ".claude\n"})
        cwd = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, cwd)
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": os.devnull}):
            out = run("folder", "claude")[1]
            self.assertIn("IGNORED by .gitignore:1:.claude", out)
            self.assertNotIn("IGNORED", run("folder", "codex")[1])


FOUND = [
    {"source": "vercel-react-kit.surge.sh", "skillId": "react-best-practices", "installs": 18924},
    {"source": "vercel-labs/agent-skills", "skillId": "vercel-react-best-practices", "installs": 992610},
    {"source": "mastra-ai/mastra", "skillId": "react-best-practices", "installs": 2872},
    {"source": "a/b", "skillId": "small\x1b[31m", "installs": 450},
    {"source": "c/d", "skillId": "smaller", "installs": 12},
]


README = ROOT / "tests/readme"  # README.md only. The test writes AGENTS.md
R, A = "README.md", "AGENTS.md"
# rule, file, text to replace, new text (None deletes the file), subject text in the message, more files
README_BAD = [
    ("README_SECTION", R, "# lending\n\n", "", "title", {}),
    (
        "README_SECTION",
        R,
        "Lending rules for one library branch. The branch desk uses it to lend books, take them back and count the fees.\n\n",
        "",
        "one paragraph",
        {},
    ),
    ("README_SECTION", R, "## Commands", "## Run", '"## Commands"', {}),
    (
        "README_SECTION",
        R,
        "## Project structure",
        "## Configuration\n\n- None.\n\n## Project structure",
        '"## Configuration" comes before "## Commands"',
        {},
    ),
    ("TREE_PATH", R, "├── catalog.py", "├── books.py", "src/lending/books.py", {}),
    ("TREE_PATH", R, "└── tests/ ", "└── test/ ", "`test`", {}),
    ("COMMAND_PATH", R, "tests/test_loans.py #", "tests/test_fees.py #", "tests/test_fees.py", {}),
    (
        "COMMAND_PATH",
        R,
        "PYTHONPATH=src python3 -m unittest discover",
        "./run.sh && python3 -m unittest discover",
        "./run.sh",
        {},
    ),
    (
        "STACK_VERSION",
        R,
        "- **Testing**: unittest",
        "- **ORM**: SQLAlchemy 1.4",
        "SQLAlchemy 1.4, but pyproject.toml has 2.0.40",
        {"pyproject.toml": '[project]\nname = "lending"\ndependencies = ["sqlalchemy==2.0.40"]\n'},
    ),
    ("POINTER", A, "Project overview: README.md", "Read the code.", "no link", {}),
    ("POINTER", A, "Project overview: README.md", None, "does not exist", {}),
]


class ReadmeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "lending"
        shutil.copytree(APP, self.root)
        shutil.copy(README / R, self.root / R)
        make(
            self.root, {A: "# AGENTS.md\n\nProject overview: README.md\n"}
        )  # a global Git ignore rule can hide a file AGENTS.md

    def lint(self):
        return [str(f) for f in steering.readme_lint(self.root / R, self.root)]

    def test_good_example_has_no_error_and_no_warning(self):
        self.assertEqual(self.lint(), [])

    def test_each_rule_reports_its_bad_case(self):
        for n, (rule, file, old, new, subject, more) in enumerate(README_BAD):
            with self.subTest(n=n, rule=rule):
                self.setUp()
                p = self.root / file
                text = p.read_text(encoding="utf-8")
                self.assertEqual(text.count(old), 1, f"the old text must occur once in {file}")
                if new is None:
                    p.unlink()
                else:
                    p.write_text(text.replace(old, new), encoding="utf-8")
                make(self.root, more)
                found = [f for f in steering.readme_lint(self.root / R, self.root) if f.rule == rule]
                self.assertTrue(any(subject in f.message for f in found), [str(f) for f in found] or f"no {rule}")

    def test_table_has_each_rule_of_the_script(self):
        rules = set(re.findall(r"put\(.*?'([A-Z][A-Z_]{2,})'", ONE_LINE))
        self.assertEqual(rules, {b[0] for b in README_BAD})

    def test_optional_sections_can_be_absent(self):
        p = self.root / R
        text = p.read_text(encoding="utf-8")
        p.write_text(
            re.sub(r"## Core concepts\n.*?(?=## Project structure)", "", text, flags=re.DOTALL), encoding="utf-8"
        )
        self.assertEqual(self.lint(), [])

    def test_other_sections_of_a_person_stay(self):
        p = self.root / R
        p.write_text(p.read_text(encoding="utf-8") + "\n## License\n\nMIT\n", encoding="utf-8")
        self.assertEqual(self.lint(), [])

    def test_claude_md_that_imports_agents_md(self):
        make(self.root, {"CLAUDE.md": "@AGENTS.md\n"})
        self.assertEqual(self.lint(), [])
        make(self.root, {"CLAUDE.md": "# CLAUDE.md\n\nThe evals are in evals/README.md.\n"})
        self.assertEqual([f.split()[0] for f in self.lint()], ["CLAUDE.md:1"])

    def test_version_comes_directly_after_the_name(self):
        make(self.root, {"package.json": '{"dependencies": {"vue": "3.5.13", "vue-router": "4.5.0"}}'})
        p = self.root / R
        p.write_text(
            p.read_text(encoding="utf-8").replace(
                "- **Testing**: unittest", "- **Framework**: Vue 3 with Vue Router 4\n- **Build**: vue@3.5"
            ),
            encoding="utf-8",
        )
        self.assertEqual(self.lint(), [])

    def test_tree_paths(self):
        block = list(
            enumerate(
                ["app/", "├── a.py   # x", "├── src/", "│   ├── <name>.py", "│   └── b/", "│       └── c.ts", "└── d/"],
                1,
            )
        )
        self.assertEqual(
            steering.tree_paths(block), [(2, "a.py"), (3, "src"), (5, "src/b"), (6, "src/b/c.ts"), (7, "d")]
        )

    def test_command_paths(self):
        self.assertEqual(steering.command_paths("./asic.sh --test  # all tests"), ["./asic.sh"])
        self.assertEqual(
            steering.command_paths("A=1 python3 -B scripts/x.py tests/specs && npm run lint"), ["scripts/x.py"]
        )
        self.assertEqual(steering.command_paths("# a comment"), [])
        self.assertEqual(steering.command_paths("python3 <plugin>/x.py"), [])

    def test_exit_codes_and_output(self):
        self.assertEqual(run("readme", self.root / R, "--root", self.root)[0], 0)
        (self.root / A).unlink()
        code, out, err = run("readme", self.root / R, "--root", self.root)
        self.assertEqual((code, out.split()[:3]), (1, ["AGENTS.md:1", "error", "POINTER"]))
        self.assertIn("errors=1 warnings=0", err)
        self.assertEqual(
            json.loads(run("readme", self.root / R, "--root", self.root, "--json")[1])[0]["rule"], "POINTER"
        )
        self.assertEqual(run("readme", self.root / "NONE.md", "--root", self.root)[0], 2)


class SkillsTests(unittest.TestCase):
    def test_rank_keeps_github_sources_with_enough_installs(self):
        self.assertEqual(
            [(s["status"], s["installs"], s["skill"], s["url"] or s["reason"]) for s in steering.rank(FOUND)],
            [
                (
                    "SKILL",
                    992610,
                    "vercel-labs/agent-skills@vercel-react-best-practices",
                    "https://github.com/vercel-labs/agent-skills",
                ),
                ("SKIP", 18924, "vercel-react-kit.surge.sh@react-best-practices", "not a GitHub source"),
                ("SKILL", 2872, "mastra-ai/mastra@react-best-practices", "https://github.com/mastra-ai/mastra"),
            ],
        )
        self.assertEqual(steering.rank(FOUND, minimum=100)[-1]["skill"], "a/b@small31m")  # no control characters

    def test_owner_first_and_only_the_window(self):
        found = [
            {"source": "fastapi/fastapi", "skillId": "fastapi", "installs": 18310},
            {"source": "wshobson/agents", "skillId": "fastapi-templates", "installs": 27733},
        ]
        found += [{"source": f"x/y{n}", "skillId": "z", "installs": 10} for n in range(steering.WINDOW)]
        found += [{"source": "microsoft/azure-skills", "skillId": "deploy", "installs": 488260}]
        r = steering.rank(found, "fastapi")
        self.assertEqual(
            [(s["skill"], s["owner"]) for s in r[:2]],
            [("fastapi/fastapi@fastapi", True), ("wshobson/agents@fastapi-templates", False)],
        )
        self.assertNotIn("microsoft/azure-skills@deploy", [s["skill"] for s in r])

    def test_limit_stops_the_list(self):
        self.assertEqual([s["status"] for s in steering.rank(FOUND, limit=1)], ["SKILL"])

    def test_command(self):
        with mock.patch.object(steering, "search", return_value=FOUND) as search:
            code, out, _ = run("skills", "react", "best", "practices", "--owner", "vercel-labs", "--min", "3000")
        search.assert_called_once_with("react best practices", "vercel-labs")
        self.assertEqual(code, 0)
        self.assertEqual(
            out,
            "SKILL 992610 vercel-labs/agent-skills@vercel-react-best-practices https://github.com/vercel-labs/agent-skills\n"
            "SKIP 18924 vercel-react-kit.surge.sh@react-best-practices not a GitHub source\n",
        )
        with mock.patch.object(steering, "search", return_value=FOUND[3:]):
            self.assertIn("SKILL none", run("skills", "x")[1])
        self.assertEqual(run("skills", "x", "--owner", "a.b")[0], 2)

    def test_standards_searches_3_queries_and_keeps_3(self):
        coding = [
            {"source": "x/y", "skillId": "fastapi-z", "installs": 4000},
            {"source": "a/b", "skillId": "fastapi-style", "installs": 7000},
        ]
        practices = [
            {"source": "wshobson/agents", "skillId": "fastapi-templates", "installs": 9000},
            {"source": "x/y", "skillId": "fastapi-z", "installs": 4000},
            {"source": "mattpocock/skills", "skillId": "code-review", "installs": 1019900},
        ]
        bare = [{"source": "fastapi/fastapi", "skillId": "fastapi", "installs": 1500}]
        with mock.patch.object(steering, "search", side_effect=[coding, practices, bare]) as search:
            code, out, _ = run("skills", "fastapi", "--standards")
        self.assertEqual(
            [c.args for c in search.call_args_list],
            [("fastapi coding standards", None), ("fastapi best practices", None), ("fastapi", None)],
        )
        self.assertEqual(
            (code, out),
            (
                0,
                (
                    "SKILL 1500 fastapi/fastapi@fastapi https://github.com/fastapi/fastapi OWNER\n"
                    "SKILL 9000 wshobson/agents@fastapi-templates https://github.com/wshobson/agents\n"
                    "SKILL 7000 a/b@fastapi-style https://github.com/a/b\n"
                ),
            ),
        )
        with mock.patch.object(steering, "search", side_effect=[coding, practices, bare]):
            r = steering.standards("fastapi", limit=9)
        self.assertEqual(
            [s["skill"] for s in r],
            ["fastapi/fastapi@fastapi", "wshobson/agents@fastapi-templates", "a/b@fastapi-style", "x/y@fastapi-z"],
        )  # once each, no code-review

    def test_network_error_stops(self):
        with mock.patch("urllib.request.urlopen", side_effect=steering.urllib.error.URLError("offline")):
            code, out, err = run("skills", "react")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("search of skills.sh failed", err)

    def test_request(self):
        with mock.patch(
            "urllib.request.urlopen", return_value=Reply(json.dumps({"skills": FOUND}).encode())
        ) as urlopen:
            self.assertEqual(steering.search("react best", "vercel-labs"), FOUND)
        req = urlopen.call_args[0][0]
        self.assertEqual(req.full_url, "https://skills.sh/api/search?q=react+best&owner=vercel-labs")
        self.assertEqual(req.get_header("Accept-encoding"), "gzip")  # a small body: the sandbox proxy cuts long streams

    def test_gzip_reply(self):
        body = gzip.compress(json.dumps({"skills": FOUND}).encode())
        with mock.patch("urllib.request.urlopen", return_value=Reply(body, {"Content-Encoding": "gzip"})):
            self.assertEqual(steering.search("react"), FOUND)

    def test_cut_reply_retries(self):
        cut = http.client.IncompleteRead(b"{", 900)
        for error in (cut, http.client.RemoteDisconnected("closed"), ConnectionResetError(54, "reset")):
            good = Reply(json.dumps({"skills": FOUND}).encode())
            with (
                self.subTest(error=type(error).__name__),
                mock.patch("time.sleep"),
                mock.patch("urllib.request.urlopen", side_effect=[error, good]) as urlopen,
            ):
                self.assertEqual(steering.search("react"), FOUND)
                self.assertEqual(urlopen.call_count, 2)

    def test_cut_reply_stops_after_3_tries(self):
        bad = [
            Reply(gzip.compress(b'{"skills": []}')[:9], {"Content-Encoding": "gzip"}),  # a cut gzip body
            Reply(b'{"skills": [{"so'),  # a cut plain body
            http.client.IncompleteRead(b"", 900),
        ]
        with mock.patch("time.sleep"), mock.patch("urllib.request.urlopen", side_effect=bad) as urlopen:
            code, out, err = run("skills", "react")
        self.assertEqual((code, out, urlopen.call_count), (2, "", 3))
        self.assertIn("search of skills.sh failed after 3 tries", err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()

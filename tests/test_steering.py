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

S, P = "SKILL.md", "rules/_topics.md"
LOAN = "rules/code-conventions/loan-changes-in-library.md"
KEY = "rules/data-access/be-find-by-key.md"
TEST = "rules/testing-standards/one-rule-in-each-test.md"
PAGE = "https://docs.python.org/3.14/library/stdtypes.html#mapping-types-dict"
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
    ("SIZE", "error", S, "## How to Use", "\n" * 60 + "## How to Use", "60 lines"),
    (
        "SIZE",
        "warning",
        TEST,
        "```python\ndef test_loan_limit",
        "```python\n" + "#\n" * 120 + "def test_loan_limit",
        "120 lines",
    ),
    ("OPEN_SECTION", "warning", S, "## When to Apply", "## Open\n\n- Local time.\n\n## When to Apply", "rules only"),
    ("OPEN_SECTION", "warning", TEST, "**Incorrect", "## Open\n\n**Incorrect", "rules only"),
    ("SECTION_MISSING", "error", S, "## When to Apply", "## When to Use", "When to Apply"),
    ("SECTION_MISSING", "error", S, "## Rules", "## Each rule", "Rules"),
    ("OLD_SECTION", "error", S, "## When to Apply", "## Tech Stack\n\n## When to Apply", "Tech Stack"),
    ("OLD_SECTION", "error", S, "## When to Apply", "## Product\n\n## When to Apply", "Product"),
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
    ("INDEX_STALE", "error", S, "- Test one loan rule in each test", "- Test one rule", "index <folder> --write"),
    ("INDEX_STALE", "error", TEST, "impact: MEDIUM", "impact: HIGH", "index <folder> --write"),
    ("INDEX_STALE", "error", P, "- all: `tests/**/*.py`", "- all: `tests/*.py`", "index <folder> --write"),
    ("TOPIC_FORM", "error", P, "## data-access: Data access", "## Data access", "a topic heading"),
    ("TOPIC_FORM", "error", P, "## data-access: Data access", "## code-conventions: Data access", "already"),
    ("TOPIC_FORM", "error", P, "- be: `src", "- server: `src", "The areas are all, be, fe"),
    ("TOPIC_FORM", "error", P, "- all: when you write a commit", "- all:", "no kind of task"),
    ("TOPIC_FORM", "error", P, "- all: when you write a commit\n", "", "no area line"),
    (
        "TOPIC_FORM",
        "error",
        P,
        "- all: `tests/**/*.py`",
        "- all: `tests/**/*.py`\n- fe: `web/**`",
        "no rule of testing-standards",
    ),
    ("RULE_FILE", "error", P, "## testing-standards: Testing", "## test-form: Testing", "has no topic"),
    ("RULE_FILE", "error", P, "- be: `src", "- all: `src", "no line for the area be"),
    ("RULE_TITLE", "error", TEST, "title: Test one loan rule in each test\n", "", "frontmatter"),
    (
        "RULE_TITLE",
        "error",
        TEST,
        "Test one loan rule in each test",
        "Change a loan only in a method of Library",
        "same title",
    ),
    ("RULE_TITLE", "error", TEST, "Test one loan rule in each test", "Test one rule " * 7, "20 words"),
    ("RULE_IMPACT", "error", TEST, "impact: MEDIUM", "impact: URGENT", "CRITICAL, HIGH"),
    ("RULE_HEADING", "error", TEST, "**Incorrect", "## Example\n\n**Incorrect", "only heading"),
    ("GLOB", "error", P, "`tests/**/*.py`", "`/tests/**/*.py`", "absolute"),
    ("GLOB", "error", P, "`tests/**/*.py`", "`tests/[a-z/*.py`", "bracket"),
    ("GLOB_NO_MATCH", "warning", P, "`tests/**/*.py`", "`spec/**/*.rb`", "spec/**/*.rb"),
    (
        "LONG_SENTENCE",
        "error",
        TEST,
        "- A test of two rules stops at the first failure and hides the second.",
        "- A test of two rules stops at the first failure and hides the second, so the team then has to run each test of the module again.",
        "27 words",
    ),
    (
        "LONG_SENTENCE",
        "error",
        S,
        "- Add or change a test\n",
        "- Add or change a test at the front desk, in the back office or in the mobile van of the branch on any day of the week\n",
        "27 words",
    ),
    ("RULE_BULLET", "error", TEST, "- A test of two rules", "A test of two rules", "bullet"),
    ("SECRET", "error", KEY, "loan = self._loans.get(loan_id)", 'api_key = "Zk29dk3jfK2LmA"', "secret"),
    (
        "RULE_WHY",
        "error",
        LOAN,
        "- Each loan rule then has one place to read and to change.\n- A second writer of a loan can go past a rule that comes later.\n\n",
        "",
        "what goes wrong",
    ),
    ("DOC_SOURCE", "error", KEY, PAGE, "https://vercel-react-kit.surge.sh/rules", "surge.sh is not evidence"),
    ("DOC_SOURCE", "error", KEY, PAGE, "http://docs.python.org/3.14/", "not https"),
    ("RULE_PARAGRAPH", "error", LOAN, "\n\n**Incorrect", "\n**Incorrect", "empty line"),
    ("EVIDENCE_LINE", "warning", LOAN, "**Correct", "**Evidence:** `a.py:7`\n\n**Correct", "no Evidence line"),
    ("REFERENCE_MISSING", "error", LOAN, "**Correct", "See https://docs.python.org/3/.\n\n**Correct", "not in"),
    ("REFERENCE_LIST", "error", KEY, "- Mapping types, dict: https", "- https", "one URL"),
    ("REFERENCE_LIST", "error", KEY, "\n## Reference\n", "\n## Reference\n\n## More\n", "last section"),
    ("REFERENCE_LIST", "error", KEY, f"\n- Mapping types, dict: {PAGE}\n", "\n", "empty"),
    ("RULE_EXAMPLE", "error", LOAN, "**Correct (the method has the rules of a return):**", "Correct:", "Incorrect"),
    (
        "RULE_EXAMPLE",
        "error",
        LOAN,
        "**Correct (the method has the rules of a return):**",
        "**Correct:**",
        "in parentheses",
    ),
    (
        "RULE_EXAMPLE",
        "error",
        LOAN,
        "changes the loan):**\n\n```python",
        "changes the loan):**\n\nToday:\n\n```python",
        "code block",
    ),
]
OLD_FILE = """# Error handling

Errors of the loans.

Applies to: `src/**/*.py`, or when you add an error

| ID | Impact | Rule |
|---|---|---|
| `err-wrap-driver` | HIGH | Hide the driver |
| `err-one-log` | LOW | Log one time |

## `err-wrap-driver`: Hide the driver (HIGH)

- A caller must not know the driver.

**Incorrect (x):**

```python
## not a heading
```

**Correct (y):**

```python
b
```

## `err-one-log`: Log one time (LOW)

- Two logs hide the cause.

**Incorrect (x):**

```python
a
```

**Correct (y):**

```python
b
```

## Reference

- logging: https://docs.python.org/3.14/library/logging.html
"""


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
        self.assertEqual(rules, {b[0] for b in BAD} | {"OLD_LAYOUT"})

    def test_code_fences_are_not_structure(self):
        p = self.dir / LOAN
        p.write_text(
            p.read_text(encoding="utf-8").replace("loan.returned = today", "## Not a heading"), encoding="utf-8"
        )
        self.assertEqual(steering.lint(self.dir), [])

    def test_the_path_of_a_rule(self):
        for path in ("rules/loose.md", "rules/data-access/deep/x.md", "rules/data-access/be-Upper.md"):
            with self.subTest(path=path):
                p = self.dir / path
                p.parent.mkdir(exist_ok=True)
                shutil.copy(self.dir / KEY, p)
                found = {(f.file, f.rule) for f in steering.lint(self.dir)}
                self.assertIn((path, "RULE_FILE"), found)
                p.unlink()

    def test_the_rules_for_a_change(self):
        cases = (
            ((["src/lending/loans.py"], []), {"loan-changes-in-library", "report-stores-no-figure", "be-find-by-key"}),
            ((["src/lending/new/module.py"], []), {"loan-changes-in-library", "report-stores-no-figure"}),
            ((["tests/test_new.py"], []), {"one-rule-in-each-test"}),
            ((["README.md"], ["git-workflow"]), {"reason-in-the-commit"}),
            ((["README.md"], ["data-access"]), set()),  # a topic with globs needs a file
        )
        for (files, names), want in cases:
            with self.subTest(files=files, names=names):
                self.assertEqual({r.path.stem for r in steering.rules_for(self.dir, files, names)}, want)
        code, out, _ = run("rules", self.dir, "--files", "tests/a.py", "--topics", "git-workflow")
        self.assertEqual(code, 0)
        self.assertEqual(
            out,
            "RULE testing-standards/one-rule-in-each-test (MEDIUM) Test one loan rule in each test\n"
            "RULE git-workflow/reason-in-the-commit (LOW) Give the reason for a changed loan rule in the commit message\n",
        )

    def test_a_glob_can_have_braces(self):
        p = self.dir / P
        p.write_text(p.read_text(encoding="utf-8").replace("`tests/**/*.py`", "`web/**/*.{ts,tsx}`"), encoding="utf-8")
        self.assertEqual(len(steering.rules_for(self.dir, ["web/a/b.tsx"], [])), 1)

    def test_a_backend_task_gets_no_frontend_rule(self):
        p = self.dir / P
        text = p.read_text(encoding="utf-8")
        p.write_text(text.replace("- be: `src", "- fe: `web/**/*.ts`\n- be: `src"), encoding="utf-8")
        shutil.copy(self.dir / KEY, self.dir / "rules/data-access/fe-find-by-key.md")
        steering.write_index(self.dir)
        text = (self.dir / S).read_text(encoding="utf-8")
        self.assertLess(text.index("Backend: `src"), text.index("Frontend: `web"))
        found = {r.path.stem for r in steering.rules_for(self.dir, ["src/lending/loans.py"], [])}
        self.assertIn("be-find-by-key", found)
        self.assertNotIn("fe-find-by-key", found)

    def test_index_sorts_the_rules_of_an_area_by_impact(self):
        p = self.dir / "rules/code-conventions/report-stores-no-figure.md"
        p.write_text(p.read_text(encoding="utf-8").replace("impact: MEDIUM", "impact: CRITICAL"), encoding="utf-8")
        steering.write_index(self.dir)
        text = (self.dir / S).read_text(encoding="utf-8")
        self.assertLess(text.index("report-stores-no-figure"), text.index("loan-changes-in-library"))
        self.assertEqual(steering.lint(self.dir, APP), [])
        self.assertEqual(run("index", self.dir)[1], "## How to Use" + text.split("## How to Use", 1)[1])

    def old(self) -> Path:
        """A skill of the layout before 2026-12-26, with a topic of one area."""
        shutil.rmtree(self.dir / "rules")
        s = self.dir / S
        head = s.read_text(encoding="utf-8").split("## How to Use")[0]
        s.write_text(
            head
            + "## Topics\n\n| 1 | [api](references/backend/api-standards.md) |\n| 2 | references/error-handling.md |\n",
            encoding="utf-8",
        )
        api = (
            OLD_FILE.replace("`err-", "`be-api-")
            .replace("Hide the driver", "Hide the table")
            .replace("Log one time", "Trace one time")
            .replace("`src/**/*.py`, or when you add an error", "`src/lending/*.py`")
        )
        make(self.dir, {"references/error-handling.md": OLD_FILE, "references/backend/api-standards.md": api})
        return s

    def test_the_old_layout_is_one_error(self):
        self.old()
        self.assertEqual([f.rule for f in steering.lint(self.dir, APP)], ["OLD_LAYOUT"])
        self.assertEqual(run("rules", self.dir)[0], 2)
        self.assertEqual(run("index", self.dir, "--write")[0], 2)

    def test_split_writes_one_file_for_each_rule(self):
        s = self.old()
        code, out, _ = run("split", self.dir)
        self.assertEqual(code, 0)
        self.assertIn("WROTE rules/api-standards/be-wrap-driver.md\n", out)
        self.assertFalse((self.dir / "references").exists())
        self.assertEqual(steering.lint(self.dir, APP), [])
        rule = (self.dir / "rules/error-handling/wrap-driver.md").read_text(encoding="utf-8")
        self.assertTrue(rule.startswith("---\ntitle: Hide the driver\nimpact: HIGH\n---\n\n- A caller must"))
        self.assertIn("## not a heading", rule)
        self.assertNotIn("Log one time", rule)
        self.assertTrue(rule.endswith("- logging: https://docs.python.org/3.14/library/logging.html\n"))
        topics = (self.dir / P).read_text(encoding="utf-8")
        self.assertIn("## api-standards: API standards\n\n- be: `src/lending/*.py`\n", topics)
        self.assertIn("- all: `src/**/*.py`, or when you add an error\n", topics)
        self.assertLess(topics.index("api-standards"), topics.index("error-handling"))
        self.assertNotIn("## Topics", s.read_text(encoding="utf-8"))
        self.assertEqual(run("split", self.dir)[0], 2)

    def test_split_takes_the_globs_of_the_first_layout(self):
        s = self.old()
        shutil.rmtree(self.dir / "references/backend")
        p = self.dir / "references/error-handling.md"
        text = p.read_text(encoding="utf-8").replace("Applies to: `src/**/*.py`, or when you add an error\n\n", "")
        p.write_text(text.replace(" (HIGH)\n", "\n\n**Impact:** HIGH. The driver changes.\n"), encoding="utf-8")
        s.write_text(
            s.read_text(encoding="utf-8").split("## Topics")[0]
            + "## Topics\n\n| Topic | Read when you touch | Or when you | File |\n|---|---|---|---|\n"
            "| Errors | `src/**/*.py` | add an error | references/error-handling.md |\n\nGenerated by spec-steering from commit 5c4bfcd.\n",
            encoding="utf-8",
        )
        self.assertEqual(run("split", self.dir)[0], 0)
        self.assertEqual(steering.lint(self.dir, APP), [])
        self.assertIn("- all: `src/**/*.py`, or when you add an error", (self.dir / P).read_text(encoding="utf-8"))
        self.assertIn("- The driver changes.", (self.dir / "rules/error-handling/wrap-driver.md").read_text())

    def test_split_needs_a_commit_first(self):
        self.old()
        git = ("git", "-C", str(self.dir), "-c", "user.name=t", "-c", "user.email=t@example.com")
        subprocess.run([*git, "init", "-q"], check=True)
        code, _, err = run("split", self.dir)
        self.assertEqual(code, 2)
        self.assertIn("Commit them first", err)
        self.assertTrue((self.dir / "references/error-handling.md").is_file())
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-q", "-m", "x"], check=True)
        self.assertEqual(run("split", self.dir)[0], 0)

    def test_exit_codes_and_output(self):
        self.assertEqual(run("lint", GOOD)[0], 0)
        p = self.dir / KEY
        p.write_text(p.read_text(encoding="utf-8").replace("- Mapping types, dict: https", "- https"), encoding="utf-8")
        code, out, err = run("lint", self.dir)
        self.assertEqual(code, 1)
        self.assertRegex(out, r"^rules/data-access/be-find-by-key\.md:\d+ error REFERENCE_LIST ")
        self.assertIn("errors=1 warnings=0", err)
        self.assertEqual(json.loads(run("lint", self.dir, "--json")[1])[0]["rule"], "REFERENCE_LIST")
        self.assertEqual(run("lint", self.dir / "rules")[0], 2)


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

    def test_each_topic_row_is_a_folder_name(self):
        rows = [r for kind in steering.topics().values() for r in kind]
        names = [r["topic"] for r in rows]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", n) for n in names))
        self.assertTrue(all(r["cover"] and r["evidence"] for r in rows))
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

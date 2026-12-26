"""Checks the detector of lint, format and type tools, and the hook that a coding agent runs after an edit."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SPEC = Path(__file__).resolve().parents[1] / "skills/spec"
sys.path.insert(0, str(SPEC / "scripts"))
import checks

# This formatter removes spaces at the end of a line. This linter refuses the word BAD.
FORMAT = "import sys, pathlib\np = pathlib.Path(sys.argv[1])\np.write_text('\\n'.join(l.rstrip() for l in p.read_text().split('\\n')))\n"
LINT = (
    "import sys, pathlib\nif 'BAD' in pathlib.Path(sys.argv[1]).read_text():\n    sys.exit(f'{sys.argv[1]}:1: BAD')\n"
)


class Repo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.git("init", "-q")

    def git(self, *args):
        git = ("git", "-c", "user.name=t", "-c", "user.email=t@example.com")
        subprocess.run([*git, *args], cwd=self.root, check=True, capture_output=True)

    def put(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


class Detector(Repo):
    def test_the_tools_of_each_area(self):
        cases = (
            ({"a.py": "", "pyproject.toml": "[tool.ruff]\n"}, "Python", ("ruff", "ruff", "")),
            ({"a.py": "", ".flake8": "", "requirements-dev.txt": "black\n"}, "Python", ("flake8", "black", "")),
            (
                {"a.ts": "", "package.json": '{"devDependencies": {"@biomejs/biome": "2", "typescript": "7"}}'},
                "JavaScript",
                ("biome", "biome", "typescript"),
            ),
            ({"a.ts": "", "eslint.config.js": "", ".prettierrc": ""}, "JavaScript", ("eslint", "prettier", "")),
            ({"a.js": ""}, "JavaScript", ("", "", "compiler")),
            ({"a.rs": ""}, "Rust", ("compiler",) * 3),
            (
                {"a.dart": "", "analysis_options.yaml": "include: package:flutter_lints/flutter.yaml"},
                "Dart",
                ("flutter_lints", "compiler", "compiler"),
            ),
            ({"a.swift": "", ".swiftlint.yml": ""}, "Swift", ("swiftlint", "", "compiler")),
        )
        for files, area, want in cases:
            with self.subTest(files=list(files)):
                for f, text in files.items():
                    self.put(f, text)
                self.assertEqual(tuple(checks.find(self.root)[area].values()), want)
                for f in files:
                    (self.root / f).unlink()

    def test_a_refused_gap_is_not_missing(self):
        self.put("a.py", "")
        self.assertEqual(checks.missing(self.root), ["Python lint", "Python format", "Python types"])
        self.put(checks.REFUSED, json.dumps({"no": {"Python types": {"quote": "no"}}}))
        self.assertEqual(checks.missing(self.root), ["Python lint", "Python format"])
        self.put(checks.REFUSED, "{")
        self.assertEqual(len(checks.missing(self.root)), 3)

    def test_a_settings_file_alone_is_no_code(self):
        self.put("vite.config.ts", "")
        self.put("lefthook.yml", "pre-commit:\n")
        self.assertEqual(checks.find(self.root), {})
        self.assertEqual(checks.lines(self.root), ["HOOK lefthook"])


class Hook(Repo):
    def setUp(self):
        super().setUp()
        self.put("tools/format.py", FORMAT)
        self.put("tools/lint.py", LINT)
        tool = lambda name: [sys.executable, "-B", str(self.root / f"tools/{name}.py")]
        item = {"in": "app", "files": ["*.py"], "format": tool("format"), "lint": tool("lint")}
        self.put(".agents/hooks/checks.json", json.dumps({"checks": [item]}))
        shutil.copy(SPEC / "checks/check_file.py", self.root / ".agents/hooks/check_file.py")
        self.put("app/clean.py", "a = 1\n")
        self.put("app/old.py", "a = 1  \n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "start")

    def hook(self, event, *args):
        r = subprocess.run(
            [sys.executable, "-B", ".agents/hooks/check_file.py", *args],
            cwd=self.root,
            input=json.dumps(event),
            capture_output=True,
            text=True,
            check=False,
        )
        return r.returncode, r.stdout, r.stderr

    def edit(self, name, text, *args):
        self.put(name, text)
        return self.hook({"cwd": str(self.root), "tool_input": {"file_path": str(self.root / name)}}, *args)

    def text(self, name):
        return (self.root / name).read_text()

    def test_it_formats_a_new_file_and_a_formatted_file_only(self):
        self.assertEqual(self.edit("app/new.py", "b = 2  \n"), (0, "", ""))
        self.assertEqual(self.text("app/new.py"), "b = 2\n")
        self.edit("app/clean.py", "a = 2  \n")
        self.assertEqual(self.text("app/clean.py"), "a = 2\n")
        self.edit("app/old.py", "a = 1  \nb = 2  \n")
        self.assertEqual(self.text("app/old.py"), "a = 1  \nb = 2  \n")
        self.assertEqual(sorted(p.name for p in (self.root / "app").iterdir()), ["clean.py", "new.py", "old.py"])

    def test_the_agent_gets_the_findings(self):
        code, out, err = self.edit("app/old.py", "BAD\n")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("old.py:1: BAD", err)
        code, out, err = self.edit("app/old.py", "BAD\n", "--copilot")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("old.py:1: BAD", json.loads(out)["additionalContext"])

    def test_other_files_get_no_check(self):
        self.assertEqual(self.edit("other/a.py", "BAD\n")[0], 0)
        self.assertEqual(self.edit("app/a.txt", "BAD\n")[0], 0)
        self.assertEqual(self.hook({"tool_input": {"file_path": str(self.root / "app/gone.py")}})[0], 0)

    def test_the_events_of_each_harness(self):
        self.put("app/old.py", "BAD\n")
        patch = "*** Begin Patch\n*** Update File: app/old.py\n@@\n-a\n+BAD\n*** End Patch"
        for event in (
            {"tool_input": {"command": patch}},
            {"toolArgs": {"path": "app/old.py"}},
            {"toolArgs": json.dumps({"path": "app/old.py"})},
            {"tool_input": {"command": "sed"}, "tool_response": {"bashEditDiff": {"changedFiles": ["app/old.py"]}}},
        ):
            with self.subTest(event=event):
                self.assertEqual(self.hook({"cwd": str(self.root), **event})[0], 2)
        self.assertEqual(self.hook({"cwd": str(self.root), "tool_input": {"command": "ls app/old.py"}})[0], 0)


if __name__ == "__main__":
    unittest.main()

"""Tests for spec_setup.py. Each test uses a temporary folder and a fixed model list."""

import contextlib
import io
import os
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/spec-setup/scripts"))
import spec_setup

LISTS = {
    "claude": {"opus": ["low", "high"], "sonnet": ["medium"]},
    "codex": {"gpt-x": ["low", "medium", "high"]},
    "copilot": {"claude-haiku-5.5": ["low", "medium"]},
    "devin": {"claude-haiku-5-5": ["low", "medium"]},
}
CHOICE = {
    "claude": "opus:high",
    "codex": "gpt-x:low",
    "copilot": "claude-haiku-5.5:medium",
    "devin": "claude-haiku-5-5:low",
}


class SetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        env = {"HOME": str(self.home), "PATH": os.environ["PATH"]}
        for patch in (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.dict(spec_setup.MODELS, {k: (lambda v=v: v) for k, v in LISTS.items()}),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        old = os.getcwd()
        os.chdir(self.home)
        self.addCleanup(os.chdir, old)

    def call(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = spec_setup.main(list(args))
        return code, out.getvalue()

    def write(self, harness, *extra, scope="user"):
        return self.call("write", harness, "--scope", scope, "--set", f"all={CHOICE[harness]}", *extra)

    def path(self, harness, scope="user"):
        return spec_setup.folder(harness, scope) / spec_setup.file_name(harness, "spec-author")

    def test_each_harness_gets_one_file_for_each_agent(self):
        expected = {
            "claude": "model: opus\neffort: high\n",
            "codex": 'model = "gpt-x"\nmodel_reasoning_effort = "low"\n',
            "copilot": "model: claude-haiku-5.5\nreasoning-effort: medium\n",
            "devin": "model: claude-haiku-5-5-low\n",
        }
        for harness, text in expected.items():
            with self.subTest(harness):
                code, out = self.write(harness)
                self.assertEqual((code, out.count("CREATE")), (0, 7))
                self.assertIn(text, self.path(harness).read_text())

    def test_codex_file_is_correct_toml(self):
        self.write("codex")
        role = tomllib.loads(self.path("codex").read_text())
        self.assertEqual(role["name"], "spec-author")
        self.assertIn("STATUS: done", role["developer_instructions"])

    def test_one_agent_can_have_its_own_model(self):
        self.write("codex", "--set", "spec-author=gpt-x:high")
        self.assertEqual(tomllib.loads(self.path("codex").read_text())["model_reasoning_effort"], "high")

    def test_second_write_changes_own_files(self):
        self.write("codex")
        self.assertEqual(self.write("codex")[1].count("SAME"), 7)
        code, out = self.write("codex", "--set", "spec-author=gpt-x:high")
        self.assertEqual((code, out.count("CHANGE")), (0, 1))

    def test_foreign_file_stops_all_writes(self):
        path = self.path("devin")
        path.parent.mkdir(parents=True)
        path.write_text("mine\n")
        code, out = self.write("devin")
        self.assertEqual(code, 1)
        self.assertIn(f"CONFLICT {path}", out)
        self.assertEqual([p.name for p in path.parent.iterdir()], [path.name])
        self.assertEqual(path.read_text(), "mine\n")
        self.assertEqual(self.write("devin", "--overwrite", str(path))[0], 0)
        self.assertEqual(path.with_name(path.name + ".bak").read_text(), "mine\n")

    def test_edited_file_is_a_conflict_and_is_not_removed(self):
        self.write("claude")
        path = self.path("claude")
        path.write_text(path.read_text() + "my rule\n")
        self.assertEqual(self.write("claude", "--set", "spec-author=opus:low")[0], 1)
        out = self.call("remove", "claude", "--scope", "user")[1]
        self.assertEqual((out.count("REMOVED"), out.count("KEPT")), (6, 1))
        self.assertTrue(path.is_file())

    def test_wrong_model_effort_or_agent(self):
        for value, message in (
            ("all=gpt-y:low", "no model"),
            ("all=gpt-x:ultra", "no effort"),
            ("other=gpt-x:low", "not correct"),
            ("spec-author=gpt-x:low", "no model for"),
        ):
            with self.subTest(value):
                code, out = self.call("write", "codex", "--scope", "user", "--set", value)
                self.assertEqual(code, 1)
                self.assertIn(message, out)
        self.assertFalse(self.path("codex").parent.exists())

    def test_the_e2e_agent_needs_its_own_choice(self):
        others = [
            f"--set=spec-{a}=gpt-x:medium"
            for a in ("author", "analyst", "diagnoser", "explorer", "implementer", "reviewer")
        ]
        code, out = self.call("write", "codex", "--scope", "user", *others)
        self.assertEqual(code, 1)
        self.assertIn("no model for: spec-e2e", out)
        code, out = self.call("write", "codex", "--scope", "user", *others, "--set", "spec-e2e=gpt-x:low")
        self.assertEqual(code, 0, out)
        text = (spec_setup.folder("codex", "user") / spec_setup.file_name("codex", "spec-e2e")).read_text()
        self.assertIn('model_reasoning_effort = "low"', text)

    def test_the_e2e_agent_keeps_the_tools_of_the_harness(self):
        """A "tools" list hides each MCP tool, such as the simulator control of the harness."""
        for harness in LISTS:
            self.assertEqual(self.write(harness)[0], 0)
        read = lambda agent: (spec_setup.folder("claude", "user") / spec_setup.file_name("claude", agent)).read_text()
        self.assertIn("\ndisallowedTools: NotebookEdit\n", read("spec-e2e"))
        self.assertNotIn("\ntools:", read("spec-e2e"))
        self.assertIn("\ntools: Read,", read("spec-author"))
        self.assertNotIn("disallowedTools", read("spec-author"))

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.write("copilot", "--dry-run")[0], 0)
        self.assertFalse(self.path("copilot").parent.exists())

    def test_project_scope(self):
        self.write("copilot", scope="project")
        self.assertTrue((self.home / ".github/agents/spec-author.agent.md").is_file())
        self.assertEqual(self.write("codex", scope="project")[0], 1)


class ParserTests(unittest.TestCase):
    def models(self, harness, outputs):
        with mock.patch.object(spec_setup, "run", lambda *c: outputs[c]):
            return {
                "codex": spec_setup.codex_models,
                "copilot": spec_setup.copilot_models,
                "devin": spec_setup.devin_models,
                "claude": spec_setup.claude_models,
            }[harness]()

    def test_lists(self):
        self.assertEqual(
            self.models(
                "codex",
                {
                    (
                        "codex",
                        "debug",
                        "models",
                    ): '{"models": [{"slug": "a", "visibility": "list", "supported_reasoning_levels": [{"effort": "low"}]}, {"slug": "b", "visibility": "hide"}]}'
                },
            ),
            {"a": ["low"]},
        )
        self.assertEqual(
            self.models(
                "devin",
                {
                    (
                        "devin",
                        "models",
                        "list",
                    ): "Claude (c)\n  claude-x-low   Claude X Low   [1M]\n  claude-x-high  Claude X High  [1M]\n  swe-2          SWE-2          [Free]\n"
                },
            ),
            {"claude-x": ["low", "high"], "swe-2": []},
        )
        self.assertEqual(
            self.models(
                "copilot",
                {
                    (
                        "copilot",
                        "help",
                        "config",
                    ): '  `model`: AI model\n    - "m-1"\n    - "m-2"\n\n  `other`: x\n    - "no"\n',
                    ("copilot", "--help"): "--reasoning-effort <level>\n  Set it [possible values: none, low]",
                },
            ),
            {"m-1": ["none", "low"], "m-2": ["none", "low"]},
        )
        self.assertEqual(
            self.models(
                "claude", {("claude", "--help"): "--effort <level>  Effort level for the session\n   (low, max)"}
            )["opus"],
            ["low", "max"],
        )


if __name__ == "__main__":
    unittest.main()

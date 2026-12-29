"""Tests the hook that asks for the goal check at the end of a turn."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / ".claude/hooks/goal_check.py"
RULE = ".claude/rules/spec-goal.md"
GIT = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]


class GoalHook(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.repo = self.tmp / "repo"
        for name in (RULE, "skills/spec/SKILL.md", "agents/spec-e2e.md", "README.md"):
            self.write(name, "old")
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.commit()

    def write(self, name, text):
        (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / name).write_text(text)

    def commit(self):
        subprocess.run([*GIT, "add", "--all"], cwd=self.repo, check=True)
        subprocess.run([*GIT, "commit", "-q", "-m", "Change"], cwd=self.repo, check=True)

    def hook(self, event="Stop", **more) -> str:
        data = {"session_id": "s1", "cwd": str(self.repo), "hook_event_name": event, **more}
        env = {**os.environ, "TMPDIR": str(self.tmp)}
        run = subprocess.run(
            [sys.executable, "-B", str(HOOK)],
            input=json.dumps(data),
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        return json.loads(run.stdout)["hookSpecificOutput"]["additionalContext"] if run.stdout else ""

    def test_a_change_gives_one_line_one_time(self):
        self.hook("SessionStart")
        self.assertEqual(self.hook(), "")
        self.write("skills/spec/SKILL.md", "new")
        text = self.hook()
        self.assertIn("skills/spec/SKILL.md", text)
        self.assertIn(RULE, text)
        self.assertNotIn("\n", text)
        self.assertEqual(self.hook(), "")

    def test_a_commit_or_a_compaction_does_not_hide_the_change(self):
        self.hook("SessionStart")
        self.write("skills/new.md", "new")
        (self.repo / "agents/spec-e2e.md").unlink()
        self.commit()
        self.hook("SessionStart", source="compact")
        self.assertRegex(self.hook(), r"agents/spec-e2e\.md, skills/new\.md")

    def test_the_corrections_of_the_check_give_no_second_line(self):
        self.hook("SessionStart")
        self.write("skills/spec/SKILL.md", "new")
        self.assertTrue(self.hook())
        self.write("skills/spec/SKILL.md", "corrected")
        self.assertEqual(self.hook(stop_hook_active=True), "")
        self.assertEqual(self.hook(), "")

    def test_another_file_or_another_repository_gives_nothing(self):
        self.hook("SessionStart")
        self.write("README.md", "new")
        self.assertEqual(self.hook(), "")
        (self.repo / RULE).unlink()
        self.write("skills/spec/SKILL.md", "new")
        self.assertEqual(self.hook(), "")
        self.assertEqual(self.hook(cwd=str(self.tmp)), "")

    def test_with_no_saved_hashes_the_last_commit_is_the_start(self):
        self.assertEqual(self.hook(), "")
        self.write("skills/spec/SKILL.md", "new")
        self.assertTrue(self.hook(session_id="s2"))

    def test_the_settings_run_the_hook(self):
        hooks = json.loads((ROOT / ".claude/settings.json").read_text())["hooks"]
        for event in ("SessionStart", "Stop"):
            args = hooks[event][0]["hooks"][0]["args"]
            self.assertEqual(args[-1], "${CLAUDE_PROJECT_DIR}/.claude/hooks/" + HOOK.name)


if __name__ == "__main__":
    unittest.main()

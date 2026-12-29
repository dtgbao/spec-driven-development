"""Checks that Taskfile.yml and the hook of Claude Code use the same tool versions."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def versions(path):
    return sorted(set(re.findall(r"\b(?:ruff|ty)@[\d.]+", (ROOT / path).read_text(encoding="utf-8"))))


class TaskfileTest(unittest.TestCase):
    def test_same_versions_as_the_hook(self):
        found = versions("Taskfile.yml")
        self.assertEqual(len(found), 2, found)
        self.assertEqual(found, versions(".claude/hooks/check_python.py"))


if __name__ == "__main__":
    unittest.main()

"""Checks the Agent Plugins manifest (agent-plugins.org, schema 1.0.0) against the Claude Code manifest."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
FIELDS = {
    "$schema",
    "name",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
    "extensions",
}
NAME = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,62}[a-z0-9])?$")


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.portable = load("plugin.json")
        self.claude = load(".claude-plugin/plugin.json")

    def test_portable_fields(self):
        self.assertEqual(self.portable["$schema"], SCHEMA)
        self.assertLessEqual(set(self.portable), FIELDS)
        self.assertLessEqual(set(self.portable.get("author", {})), {"name", "email", "url"})
        name = self.portable["name"]
        self.assertRegex(name, NAME)
        self.assertNotIn("--", name)
        self.assertNotIn("..", name)

    def test_same_as_claude(self):
        for key in ("name", "version", "description", "license", "keywords", "author"):
            self.assertEqual(self.portable.get(key), self.claude.get(key), key)

    def test_no_codex_manifest(self):
        self.assertFalse((ROOT / ".codex-plugin").exists())


if __name__ == "__main__":
    unittest.main()

"""Tests of evals/start.py with small apps. No test uses Docker or a model."""

import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evals"))
import grade
import run
import start

SERVER = """#!/bin/sh
echo starting
mkdir data || exit 3
exec {python} -m http.server {port} --bind 127.0.0.1
"""
PAGE = '<link rel="icon" href="none.png"><link rel="stylesheet" href="/a.css"><script src="/a.js"></script>'


class Start(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.write("start.sh", SERVER.format(python=sys.executable, port=self.port)).chmod(0o755)
        for name, text in (("index.html", PAGE), ("a.css", ""), ("a.js", ""), (".gitignore", "data\nbuilt.js\n")):
            self.write(name, text)
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        patch = mock.patch.object(start, "docker", lambda *_: [])
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, name: str, text: str) -> Path:
        (self.repo / name).write_text(text)
        return self.repo / name

    def check(self, wait: float = 4) -> dict:
        found = start.start(self.repo, self.port, wait=wait)
        self.assertEqual(start.answer(f"http://127.0.0.1:{self.port}/")[0], 0, "the app runs after the check")
        return found

    def test_a_good_app(self):
        (self.repo / "data").mkdir()  # Git ignores it, so the checkout does not have it
        self.assertEqual(self.check(20)["ok"], True)
        self.assertEqual(sorted(p.name for p in self.repo.iterdir() if p.name != ".git"),
                         [".gitignore", "a.css", "a.js", "data", "index.html", "start.sh"])  # fmt: skip

    def test_a_program_in_the_background_is_stopped(self):
        text = SERVER.format(python=sys.executable, port=self.port).replace("exec ", "") + "echo done\n"
        self.write("start.sh", text.replace("127.0.0.1\n", "127.0.0.1 &\n"))
        self.assertTrue(self.check(20)["ok"])

    def test_bad_apps(self):
        def no_script():
            (self.repo / "start.sh").unlink()

        def no_build():  # the page needs a file that only the computer of the developer has
            self.write("built.js", "")
            self.write("index.html", '<script src="/built.js"></script>')

        def stops():
            self.write("start.sh", "#!/bin/sh\necho no database\nexit 1\n")

        def no_page():
            (self.repo / "index.html").rename(self.repo / "a.html")
            self.write("start.sh", "#!/bin/sh\nsleep 60\n")

        for broken, detail in (
            (no_build, "GET /built.js gives 404"),
            (stops, "exit code 1. Last lines: no database"),
            (no_page, "GET / gives no answer"),
            (no_script, "No such file"),
        ):
            with self.subTest(broken.__name__):
                broken()
                found = self.check()
                self.assertFalse(found["ok"])
                self.assertIn(detail, found["detail"])

    def test_a_port_in_use(self):
        with (
            socket.create_server(("127.0.0.1", self.port)) as _,
            mock.patch.object(start, "answer", lambda _: (200, "")),
        ):
            self.assertIn("another program", start.start(self.repo, self.port)["detail"])


class BaseApp(unittest.TestCase):
    """The app that evals 3 to 23 change."""

    def test_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "app"
            run.make_repo(repo, "assets-app")
            files = subprocess.run(["git", "ls-files"], cwd=repo, capture_output=True, text=True, check=True).stdout
            self.assertNotRegex(files, r"node_modules|\.venv|/dist/|__pycache__|\.specs")
            self.assertTrue(os.access(repo / "start.sh", os.X_OK))
            run.set_ports(repo, 55400)
            text = (repo / "dev.env").read_text()
            for line in ("APP_PORT=55400", "BUCKET_PORT=55401", "TEST_BUCKET_PORT=55402", "DASHBOARD_PORT=55403"):
                self.assertIn(f"\n{line}\n", text)
            self.assertIn("http://127.0.0.1:55400 ", (repo / "README.md").read_text())
            left = subprocess.run(
                ["git", "grep", "-lE", r"\b5530[0-9]\b"], cwd=repo, capture_output=True, text=True, check=False
            )
            self.assertEqual(left.stdout, "")


class Check(unittest.TestCase):
    def test_grade(self):
        for summary, passed in (({"start": {"ok": True}}, True), ({"start": {"ok": False}}, False), ({}, False)):
            with self.subTest(summary):
                r = cast("grade.Run", SimpleNamespace(summary=summary))
                self.assertIs(grade.starts(r)[0], passed)


if __name__ == "__main__":
    unittest.main()

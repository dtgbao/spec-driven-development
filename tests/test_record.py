"""The recorder of a session that a person drove: its streams must give the grader the same data as a run of run.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))
import grade
import record

QUESTION = {"question": "Which database?", "header": "Data", "options": [{"label": "SQLite"}, {"label": "Postgres"}]}


def at(n: int) -> str:
    return f"2026-12-26T10:00:{n:02d}.000Z"


def user(n: int, content, **more) -> dict:
    return {"type": "user", "timestamp": at(n), "message": {"role": "user", "content": content}, **more}


def assistant(n: int, *content: dict) -> dict:
    message = {"id": f"m{n}", "model": "claude-sonnet-5-6", "content": list(content), "usage": {"input_tokens": 10}}
    return {"type": "assistant", "timestamp": at(n), "message": message}


def text(words: str) -> dict:
    return {"type": "text", "text": words}


def use(name: str, id_: str, **given) -> dict:
    return {"type": "tool_use", "name": name, "id": id_, "input": given}


def result(id_: str, words: str) -> list[dict]:
    return [{"type": "tool_result", "tool_use_id": id_, "content": words}]


SESSION = [
    user(1, "Wait for my first request."),
    assistant(2, text("Ready.")),
    user(3, "<command-name>/sdd:spec</command-name>\n<command-args>new shop</command-args>", origin={"kind": "human"}),
    user(4, [text("Base directory for this skill")], isMeta=True),
    assistant(5, text("Two databases fit."), use("AskUserQuestion", "q1", questions=[QUESTION])),
    user(
        6, result("q1", "answered"), toolUseResult={"questions": [QUESTION], "answers": {"Which database?": "SQLite"}}
    ),
    assistant(7, use("Agent", "a1", subagent_type="sdd:spec-explorer", prompt="Look")),
    user(10, result("a1", "Found it")),
    assistant(11, text("The gate is open.")),
    user(12, "A summary of the session", isCompactSummary=True),
    user(13, "<task-notification>done</task-notification>", origin={"kind": "task-notification"}),
    user(14, [text("I approve.<system-reminder>a note</system-reminder>")], origin={"kind": "human"}),
    assistant(15, text("Done.")),
]
SUBAGENT = [user(8, "Look"), assistant(9, use("Read", "r1", file_path="a.py"))]
COST = {
    "type": "cost-state",
    "totalCostUSD": 1.25,
    "modelUsage": {"claude-sonnet-5-6": {"inputTokens": 40, "outputTokens": 2, "costUSD": 1.25}},
}


def write(file: Path, rows: list[dict]) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("".join(json.dumps(r) + "\n" for r in rows))


class Record(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo, self.logs = self.tmp / "shop", self.tmp / "logs"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.commit("CLAUDE.md", "rules\n")

    def git(self, *args: str) -> None:
        who = ["-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *who, *args], cwd=self.repo, check=True)

    def commit(self, name: str, body: str) -> None:
        (self.repo / name).write_text(body)
        self.git("add", "--all")
        self.git("commit", "-q", "-m", name)

    def session(self, *more: dict) -> None:
        write(self.logs / "s1.jsonl", [*SESSION, *more])
        write(self.logs / "s1/subagents/agent-x.jsonl", SUBAGENT)
        (self.logs / "s1/subagents/agent-x.meta.json").write_text(json.dumps({"toolUseId": "a1"}))

    def record(self) -> tuple[dict, Path]:
        summary = record.record(self.repo, self.tmp / "it", {"id": 1, "name": "shop"}, folder=self.logs)
        return summary, self.tmp / "it/eval-1-shop/claude-code/run-1"

    def test_a_session_gives_the_data_of_a_run(self):
        self.session(COST)
        write(self.logs / "other.jsonl", [user(1, "Fix a typo"), assistant(2, text("Fixed."))])
        self.commit("app.py", "print('committed')\n")
        (self.repo / "new.py").write_text("print('not committed')\n")
        summary, run_dir = self.record()

        self.assertEqual((summary["sessions"], summary["cost_usd"]), (1, 1.25))
        self.assertEqual([t["subagents"] for t in summary["turns"]], [["spec-explorer"], []])
        words = (run_dir / "outputs/transcript.md").read_text()
        for part in (
            "**User:** /sdd:spec new shop",
            "Two databases fit.",
            "Answer: SQLite",
            "The gate is open.",
            "**User:** I approve.\n",
        ):
            self.assertIn(part, words)
        for part in ("Wait for my first", "Fix a typo", "A summary", "task-notification", "a note"):
            self.assertNotIn(part, words)
        run = grade.Run(run_dir)
        self.assertEqual(run.calls["spec-explorer"], [("Read", {"file_path": "a.py"})])
        self.assertIn("print('committed')", run.diff)
        self.assertIn("print('not committed')", run.diff)
        self.assertNotIn("rules", run.diff)
        self.assertTrue((self.repo / "new.py").is_file())

    def test_an_open_session_has_tokens_and_no_cost(self):
        self.session()
        with (self.logs / "s1.jsonl").open("a") as f:
            f.write('{"type": "assis')  # the harness writes this line now
        summary, run_dir = self.record()
        self.assertEqual(summary["cost_usd"], 0)
        self.assertEqual(json.loads((run_dir / "timing.json").read_text())["tokens"]["input"], 50)

    def test_no_spec_session(self):
        write(self.logs / "s1.jsonl", [user(1, "Fix a typo")])
        with self.assertRaises(SystemExit):
            self.record()


if __name__ == "__main__":
    unittest.main()

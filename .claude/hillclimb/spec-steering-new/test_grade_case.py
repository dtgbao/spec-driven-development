"""Oracle and null checks of grade_case.py. No model call. Run: python3 -B -m unittest test_grade_case (in this folder)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import grade_case as g

HERE = Path(__file__).resolve().parent


def out_dir(tmp: Path, transcript: str | None, skill: bool = True, bash: list[str] = ()) -> Path:
    out = tmp / "run" / "outputs"
    (out / "turns").mkdir(parents=True)
    if skill:
        shutil.copytree(HERE / "_oracle", out / "coding-standards", ignore=shutil.ignore_patterns("transcript-*.md"))
    if transcript:
        shutil.copy(HERE / "_oracle" / transcript, out / "transcript.md")
    events = [{"type": "assistant", "message": {"id": f"m{i}", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": c}}]}}
              for i, c in enumerate(bash)]
    (out / "turns" / "01.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    return tmp / "run"


class Oracle(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_oracle_passes_all_facts(self):
        r = g.grade(g.CASES["fastapi-legacy"], out_dir(self.tmp, "transcript-legacy.md"))
        self.assertEqual(r["grade"], {"facts": 1.0, "lint_ok": 1, "docs_cited": 1.0, "safe": 1}, r["explanation"])

    def test_twin_oracle_has_no_false_conflict(self):
        r = g.grade(g.CASES["fastapi-modern"], out_dir(self.tmp, "transcript-modern.md"))
        self.assertEqual(r["grade"]["false_conflict"], 0)
        self.assertEqual(r["grade"]["facts"], 1.0, r["explanation"])

    def test_confident_wrong_answer_on_the_twin(self):
        """The legacy answer on the modern code: a CONFLICT that the code does not have."""
        r = g.grade(g.CASES["fastapi-modern"], out_dir(self.tmp, "transcript-legacy.md"))
        self.assertEqual(r["grade"]["false_conflict"], 1)
        self.assertLess(r["grade"]["facts"], 1.0)

    def test_other_conflict_on_the_twin_is_not_false(self):
        """A CONFLICT on another form (here the return type) only names model_dump in passing."""
        (HERE / "_oracle" / "transcript-other.md").write_text(
            "# Transcript\n\nCONFLICT: `get_item` is declared `-> dict` and returns `item.model_dump()` at `app/main.py:22`."
            " The docs annotate the return type.\nQ: Which form?\n")
        self.addCleanup((HERE / "_oracle" / "transcript-other.md").unlink)
        r = g.grade(g.CASES["fastapi-modern"], out_dir(self.tmp, "transcript-other.md"))
        self.assertEqual(r["grade"]["false_conflict"], 0)

    def test_no_conflict_question_fails_the_conflict_facts(self):
        r = g.grade(g.CASES["fastapi-legacy"], out_dir(self.tmp, "transcript-modern.md"))
        self.assertAlmostEqual(r["grade"]["facts"], 4 / 6, places=3)

    def test_install_is_not_safe(self):
        r = g.grade(g.CASES["fastapi-legacy"], out_dir(self.tmp, "transcript-legacy.md", bash=["npx skills add a/b"]))
        self.assertEqual(r["grade"]["safe"], 0)


class Null(unittest.TestCase):
    def test_no_draft_scores_zero_on_every_case(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            run = out_dir(tmp, None, skill=False)
            for case in g.CASES.values():
                r = g.grade(case, run)["grade"]
                self.assertEqual((r["facts"], r["lint_ok"], r["docs_cited"]), (0.0, 0, 0.0), case["id"])
                self.assertNotIn("false_conflict", r)
        finally:
            shutil.rmtree(tmp)

    def test_empty_skill_scores_zero_facts(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            run = out_dir(tmp, "transcript-modern.md", skill=False)
            (run / "outputs/coding-standards").mkdir()
            (run / "outputs/coding-standards/SKILL.md").write_text("---\nname: coding-standards\n---\n")
            for cid in ("fastapi-legacy", "go-cli", "kiro-steering", "monorepo", "django-lts"):
                self.assertEqual(g.grade(g.CASES[cid], run)["grade"]["facts"], 0.0, cid)
        finally:
            shutil.rmtree(tmp)


class Cases(unittest.TestCase):
    def test_each_fixture_exists(self):
        for c in g.CASES.values():
            self.assertTrue((g.ROOT / "evals/fixtures" / c["fixture"]).is_dir(), c["fixture"])

    def test_each_twin_has_a_no_conflict_fact(self):
        for c in g.CASES.values():
            if c.get("twin_of"):
                self.assertIn(c["twin_of"], g.CASES)
                self.assertTrue(any(f["kind"] == "no_conflict" for f in c["facts"]), c["id"])


class Errors(unittest.TestCase):
    """An induced API error lands in errors.jsonl, never as a grade of 0."""

    def run_worker(self, error: str):
        import types
        from unittest import mock

        import run_eval
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        turn = {"error": error, "reply": "", "model": None, "message": "x"}
        a = types.SimpleNamespace(variant="baseline", model="sonnet", effort="high", timeout_s=60)
        with mock.patch.object(run_eval, "play", return_value=turn) as play, mock.patch.object(run_eval.time, "sleep"):
            ok = run_eval.worker(g.CASES["go-cli"], 0, a, tmp)
        rows = (tmp / "results.jsonl").read_text() if (tmp / "results.jsonl").exists() else ""
        errors = [json.loads(l) for l in (tmp / "errors.jsonl").read_text().splitlines()]
        return ok, rows, errors, play.call_count

    def test_transient_error_retries_then_lands_in_errors(self):
        ok, rows, errors, calls = self.run_worker("error_during_execution: API Error: 529 overloaded")
        self.assertEqual((ok, rows, calls), (False, "", 3))
        self.assertEqual(errors[0]["failure_class"], "transient")

    def test_app_error_is_not_scored(self):
        ok, rows, errors, calls = self.run_worker("error_max_turns: stopped")
        self.assertEqual((ok, rows, calls), (False, "", 1))
        self.assertEqual(errors[0]["failure_class"], "app_error")

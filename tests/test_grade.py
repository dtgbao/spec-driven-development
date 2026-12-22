"""Tests of the judge votes in evals/grade.py. No test calls a model."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evals"))
import grade  # noqa: E402


def vote(*passed: bool) -> list[dict]:
    return [{"id": i, "passed": p, "evidence": f"says {p}"} for i, p in enumerate(passed, 1)]


class JudgeVotes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "outputs").mkdir()
        self.run_ = SimpleNamespace(dir=self.dir, out=self.dir / "outputs")
        self.items = [("first", grade.judge()), ("second", grade.judge())]

    def judged(self, *replies, call=True):
        with mock.patch.object(grade, "run_judge", side_effect=list(replies)) as model:
            try:
                return grade.judged(self.run_, self.items, "sonnet", call), model.call_count
            except RuntimeError as e:
                return e, model.call_count

    def test_the_majority_decides_and_gives_the_evidence(self):
        got, calls = self.judged(vote(True, False), vote(False, False), vote(True, True))
        self.assertEqual([ok for ok, _ in got], [True, False])
        self.assertIn("2 of 3 votes): says True", got[0][1])
        self.assertIn("2 of 3 votes): says False", got[1][1])
        self.assertEqual(calls, 3)
        self.assertEqual(self.judged(), (got, 0))  # the second grade reads the file

    def test_no_judge_calls_no_model(self):
        got, calls = self.judged(call=False)
        self.assertEqual((calls, got[0]), (0, (False, "not judged: run grade.py without --no-judge")))

    def test_a_file_with_one_vote_stays_valid(self):
        self.judged(*[vote(True, True)] * 3)
        file = self.dir / "judge.json"
        key = next(iter(json.loads(file.read_text())))
        file.write_text(json.dumps({key: {"model": "sonnet", "verdicts": vote(True, False)}}))
        got, calls = self.judged(call=False)
        self.assertEqual(([ok for ok, _ in got], calls), ([True, False], 0))
        got, calls = self.judged(vote(False, True), vote(False, True))  # a new grade adds the two missing votes
        self.assertEqual(([ok for ok, _ in got], calls), ([False, True], 2))

    def test_a_failed_call_keeps_the_other_votes(self):
        got, _ = self.judged(vote(True, True), RuntimeError("judge exit 1"), vote(True, True))
        self.assertIsInstance(got, RuntimeError)
        got, calls = self.judged(vote(True, True))
        self.assertEqual(([ok for ok, _ in got], calls), ([True, True], 1))

    def test_a_missing_verdict_is_not_a_pass(self):
        got, _ = self.judged(vote(True), vote(True), vote(True, True))
        self.assertEqual([ok for ok, _ in got], [True, False])


if __name__ == "__main__":
    unittest.main()

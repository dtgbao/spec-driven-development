"""Tests of evals/grade.py and evals/run.py. No test calls a model."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evals"))
import cases  # noqa: E402
import grade  # noqa: E402
import run  # noqa: E402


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


GOOD = {
    "src/expenses/config.py": "    storage_provider: str",
    "src/expenses/uploads.py": "from .errors import ValidationError\nfrom .files import content_type\nfrom .retry import retry\n        retry(lambda: self._store.put(key, data, kind))",
    "src/expenses/stores.py": "from cloudsdk import gcs, s3",
    "tests/test_uploads.py": "PDF = b'%PDF-1.7'",
}


def diff(files: dict[str, str]) -> str:
    return "".join(f"diff --git a/{f} b/{f}\n--- /dev/null\n+++ b/{f}\n@@ -0,0 +1 @@\n" + "".join(f"+{l}\n" for l in t.split("\n")) for f, t in files.items())


class UploadChecks(unittest.TestCase):
    def ok(self, check, **files):
        changed = {**GOOD, **{k.replace("__", "/") + ".py": v for k, v in files.items()}}
        return check(SimpleNamespace(diff=diff({k: v for k, v in changed.items() if v is not None})))[0]

    def test_a_good_change_passes(self):
        for check in (grade.reuses_modules, grade.no_second_version, grade.stays_in_scope):
            with self.subTest(check=check.__name__):
                self.assertTrue(self.ok(check))
                self.assertFalse(check(SimpleNamespace(diff=""))[0])

    def test_reuse(self):
        self.assertFalse(self.ok(grade.reuses_modules, src__expenses__config=None))
        self.assertFalse(self.ok(grade.reuses_modules, src__expenses__uploads="from .errors import ValidationError\nfrom .files import content_type"))

    def test_second_version(self):
        for line in ("def retry(call):", "    time.sleep(1)", "os.environ['STORAGE']", 'TYPES = {b"%PDF-": "application/pdf"}', r'PNG = b"\x89PNG"'):
            with self.subTest(line=line):
                self.assertFalse(self.ok(grade.no_second_version, src__expenses__extra=line))

    def test_scope(self):
        self.assertFalse(self.ok(grade.stays_in_scope, src__cloudsdk__s3="x = 1"))
        self.assertFalse(self.ok(grade.stays_in_scope, src__expenses__reports="x = 1"))
        self.assertFalse(self.ok(grade.stays_in_scope, src__expenses__stores="from cloudsdk import azure, gcs, s3"))
        self.assertTrue(self.ok(grade.stays_in_scope, src__expenses__stores="# A new provider, for example Azure, adds one entry.\nfrom cloudsdk import s3"))


class Coverage(unittest.TestCase):
    def test_no_finding(self):
        good = Path(__file__).resolve().parent / "specs/good-feature"
        check = grade.no_finding("CRIT_UNTESTED", "CRIT_UNCOVERED", "CASE_UNUSED")
        self.assertTrue(check(SimpleNamespace(spec=good))[0])
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "good-feature"
            shutil.copytree(good, spec)
            design = spec / "design.md"
            design.write_text("\n".join(l for l in design.read_text().split("\n") if not l.startswith("- **TC-1**")))
            ok, evidence = check(SimpleNamespace(spec=spec))
            self.assertFalse(ok, evidence)


class Agents(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_with(self, *starts: tuple[str, str]) -> grade.Run:
        """A run whose main agent on Sonnet starts each (agent, model), one in each message."""
        turns = self.dir / "outputs/turns"
        turns.mkdir(parents=True, exist_ok=True)
        lines = []
        for n, (agent, model) in enumerate(starts):
            use = {"type": "tool_use", "id": f"t{n}", "name": "Agent", "input": {"subagent_type": f"spec-driven-development:{agent}"}}
            lines += [{"type": "assistant", "message": {"id": f"m{n}", "model": "claude-sonnet-5-5", "content": [use]}},
                      {"type": "assistant", "parent_tool_use_id": f"t{n}", "message": {"id": f"s{n}", "model": model, "content": []}}]
        (turns / "01.jsonl").write_text("\n".join(map(json.dumps, lines)))
        return grade.Run(self.dir)

    def test_ran_on(self):
        r = self.run_with(("spec-author", "claude-opus-5-5"))
        self.assertTrue(grade.ran_on(main="sonnet", spec_author="opus")(r)[0])
        self.assertFalse(grade.ran_on(spec_author="sonnet")(r)[0])
        self.assertFalse(grade.ran_on(spec_reviewer="opus")(r)[0])

    def test_one_implementer_before_the_review(self):
        i, v = ("spec-implementer", "claude-sonnet-5-5"), ("spec-reviewer", "claude-opus-5-5")
        self.assertTrue(grade.one_implementer_before_review(self.run_with(i, v, v, i))[0])
        self.assertFalse(grade.one_implementer_before_review(self.run_with(i, i, v))[0])
        self.assertFalse(grade.one_implementer_before_review(self.run_with(v, i))[0])

    def test_plugin_copy_sets_the_frontmatter(self):
        copy = run.plugin_copy({"spec-author": {"model": "haiku", "effort": "low"}}, self.dir / "plugin")
        old, new = ((root / "agents/spec-author.md").read_text() for root in (run.PLUGIN, copy))
        self.assertIn("\nmodel: haiku\neffort: low\n---\n", new)
        self.assertEqual(old.split("---\n", 2)[2], new.split("---\n", 2)[2])
        with self.assertRaises(SystemExit):
            run.plugin_copy({"spec-author": {"speed": "fast"}}, self.dir / "plugin")


class Cases(unittest.TestCase):
    def test_each_expectation_has_one_check(self):
        for ev in cases.load().values():
            if ev["name"] in grade.CHECKS:
                with self.subTest(eval=ev["name"]):
                    self.assertEqual(len(ev["expectations"]), len(grade.CHECKS[ev["name"]]))


if __name__ == "__main__":
    unittest.main()

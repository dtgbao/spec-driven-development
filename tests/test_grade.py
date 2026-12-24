"""Tests of evals/grade.py and evals/run.py. No test calls a model."""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evals"))
import cases
import collect
import grade
import run


def fake_run(**parts) -> grade.Run:
    """A run with only the parts that a check reads."""
    return cast("grade.Run", SimpleNamespace(**parts))


def vote(*passed: bool) -> list[dict]:
    return [{"id": i, "passed": p, "evidence": f"says {p}"} for i, p in enumerate(passed, 1)]


class JudgeVotes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "outputs").mkdir()
        self.run_ = fake_run(dir=self.dir, out=self.dir / "outputs")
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
        got, _ = self.judged(*[vote(True)] * 6)
        self.assertIsInstance(got, RuntimeError)
        self.assertFalse((self.dir / "judge.json").exists())

    def test_an_incomplete_vote_gets_a_new_call(self):
        """Iteration-29: one vote of eval 41 had 1 of 5 verdicts, and the other 4 counted as failures."""
        got, calls = self.judged([{"id": 1, "passed": True}, {"expectations_note": ""}], *[vote(True, True)] * 3)
        self.assertEqual(([ok for ok, _ in got], calls), ([True, True], 4))
        self.assertIn("3 of 3 votes", got[1][1])

    def test_a_full_vote_can_leave_out_an_id(self):
        got, calls = self.judged(*[[{"id": 1, "passed": True}, {"passed": False, "evidence": "no"}]] * 3)
        self.assertEqual(([ok for ok, _ in got], calls), ([True, False], 3))

    def test_a_saved_incomplete_vote_does_not_count(self):
        self.judged(*[vote(True, True)] * 3)
        file = self.dir / "judge.json"
        saved = json.loads(file.read_text())
        next(iter(saved.values()))["votes"][1] = vote(True)
        file.write_text(json.dumps(saved))
        got, calls = self.judged(vote(True, False))
        self.assertEqual((calls, got[1][1]), (1, "judge (sonnet, 2 of 3 votes): says True"))

    def test_the_evidence_comes_before_the_verdict(self):
        """A judge that writes the verdict first can then find evidence against it."""
        form = grade.judge_prompt(["first"], "none").rpartition("Return only")[2]
        self.assertLess(form.index('"evidence"'), form.index('"passed"'))


class Coverage(unittest.TestCase):
    def test_no_finding(self):
        good = Path(__file__).resolve().parent / "specs/good-feature"
        check = grade.no_finding("CRIT_UNTESTED", "CRIT_UNCOVERED", "CASE_UNUSED")
        self.assertTrue(check(fake_run(spec=good))[0])
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "good-feature"
            shutil.copytree(good, spec)
            design = spec / "design.md"
            design.write_text("\n".join(l for l in design.read_text().split("\n") if not l.startswith("- **TC-1**")))
            ok, evidence = check(fake_run(spec=spec))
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
            use = {
                "type": "tool_use",
                "id": f"t{n}",
                "name": "Agent",
                "input": {"subagent_type": f"sdd:{agent}"},
            }
            lines += [
                {"type": "assistant", "message": {"id": f"m{n}", "model": "claude-sonnet-5-5", "content": [use]}},
                {
                    "type": "assistant",
                    "parent_tool_use_id": f"t{n}",
                    "message": {"id": f"s{n}", "model": model, "content": []},
                },
            ]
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

    def test_a_call_with_a_wrong_agent_name_starts_no_subagent(self):
        i, v = ("spec-implementer", "claude-sonnet-5-5"), ("spec-reviewer", "claude-opus-5-5")
        self.run_with(i, i, v)
        log = self.dir / "outputs/turns/01.jsonl"
        lines = log.read_text().splitlines()

        def result(text):
            block = {"type": "tool_result", "tool_use_id": "t0", "is_error": True, "content": text}
            log.write_text(
                "\n".join(
                    [
                        *lines[:2],
                        json.dumps({"type": "user", "message": {"role": "user", "content": [block]}}),
                        *lines[2:],
                    ]
                )
            )
            return grade.one_implementer_before_review(grade.Run(self.dir))

        self.assertEqual(
            result("Agent type 'spec-implementer' not found. Available agents: claude"),
            (True, "1 spec-implementer before the first review, 1 in the run"),
        )
        self.assertFalse(result("The subagent stopped with an error")[0])  # this one started

    def test_plugin_copy_sets_the_frontmatter(self):
        copy = run.plugin_copy({"spec-author": {"model": "haiku", "effort": "low"}}, self.dir / "plugin")
        old, new = ((root / "agents/spec-author.md").read_text() for root in (run.PLUGIN, copy))
        self.assertIn("\nmodel: haiku\neffort: low\n---\n", new)
        self.assertEqual(old.split("---\n", 2)[2], new.split("---\n", 2)[2])
        with self.assertRaises(SystemExit):
            run.plugin_copy({"spec-author": {"speed": "fast"}}, self.dir / "plugin")


class Timing(unittest.TestCase):
    def seconds(self, *turns):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "turns").mkdir()
            for n, events in enumerate(turns, 1):
                (Path(tmp) / "turns" / f"{n:02d}.jsonl").write_text("\n".join(json.dumps(e) for e in events))
            return collect.timing(Path(tmp))["total_duration_seconds"]

    def test_clock_time_counts_the_wait_for_a_subagent(self):
        result = {"type": "result", "session_id": "a", "duration_ms": 5000}
        self.assertEqual(
            self.seconds(
                [{"type": "user", "timestamp": "2026-12-22T07:00:00.000Z"}, result],
                [{"type": "assistant", "timestamp": "2026-12-22T07:03:20.500Z"}, result],
            ),
            200.5,
        )

    def test_the_tokens_and_the_cost_include_the_subagents(self):
        """modelUsage and total_cost_usd hold the session so far, and usage holds only the main agent."""

        def result(session: str, cost: float, **models: tuple[int, int, int, int]) -> dict:
            keys = [k for k, _ in collect.KINDS.values()]
            return {
                "type": "result",
                "session_id": session,
                "total_cost_usd": cost,
                "usage": {"input_tokens": 1, "cache_read_input_tokens": 10},
                "modelUsage": {m: {**dict(zip(keys, n)), "costUSD": cost / len(models)} for m, n in models.items()},
            }

        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "turns").mkdir()
            events = [
                result("a", 0.2, sonnet=(1, 2, 3, 4)),
                result("a", 0.6, sonnet=(2, 4, 6, 8), opus=(1, 1, 1, 1)),  # the same session, one turn later
                result("b", 0.1, sonnet=(10, 0, 0, 0)),
            ]
            for n, e in enumerate(events):
                (Path(tmp) / "turns" / f"{n}.jsonl").write_text(json.dumps(e))
            t = collect.timing(Path(tmp))
        self.assertEqual((t["total_tokens"], t["main_agent_tokens"], t["cost_usd"]), (34, 33, 0.7))
        self.assertEqual(t["tokens"], {"input": 13, "output": 5, "cache_write": 7, "cache_read": 9})
        self.assertEqual({m: v["cost_usd"] for m, v in t["by_model"].items()}, {"sonnet": 0.4, "opus": 0.3})
        self.assertEqual([s["tokens"] for s in t["by_session"]], [24, 10])

    def test_the_wait_for_a_usage_limit_does_not_count(self):
        event = lambda clock: {"type": "user", "session_id": "a", "timestamp": f"2026-12-22T{clock}.000Z"}
        self.assertEqual(
            self.seconds(
                [event("07:00:00"), event("07:01:00")],
                [event("07:01:05"), event("07:02:00")],  # the 5 seconds of the simulated user count
                [event("10:00:00"), event("10:00:30")],
            ),
            150.0,
        )

    def test_no_timestamps(self):
        self.assertEqual(self.seconds([{"type": "result", "session_id": "a", "duration_ms": 5000}]), 5.0)


class Stages(unittest.TestCase):
    """An eval with two stages. Each stage starts a new session."""

    def test_a_session_error_stops_the_eval_and_resume_continues_it(self):
        ev = {
            "id": 1,
            "name": "x",
            "fixture": "lending",
            "stages": [
                {"prompt": p, "simulated_user": "yes", "stop": {"file": "never", "max_turns": 3}}
                for p in ("one", "two")
            ],
        }
        sent = []

        def turns(*replies):
            script = iter(replies)

            def play(work, name, message, *, new_session=False, **_):
                meta = work / f"{name}.json"
                m = json.loads(meta.read_text()) if meta.exists() else {"turns": []}
                sessions = [t["session"] for t in m["turns"]]
                session = f"s{len(set(sessions)) + 1}" if new_session or not sessions else sessions[-1]
                turn = {"session": session, "message": message, "reply": "", "error": None, **next(script)}
                meta.write_text(json.dumps({"turns": [*m["turns"], turn]}))
                sent.append((session, message.split(" Script:")[0][:30]))
                return turn

            return mock.patch.object(run, "play", play)

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(run, "collect") as collected:
            args = ev, {1: ev}, Path(tmp) / "work", Path(tmp) / "it"
            args[2].mkdir()
            with (
                turns({"reply": "done."}, {"reply": "ok?"}, {"error": "limit"}),
                self.assertRaisesRegex(RuntimeError, "stopped at turn 3"),
            ):
                run.run_one(*args, SimpleNamespace(run=1, model=None, effort=None, resume=False))
            with turns({"reply": "done."}):
                run.run_one(*args, SimpleNamespace(run=1, model=None, effort=None, resume=True))
        self.assertEqual([s for s, _ in sent], ["s1", "s2", "s2", "s2"])
        self.assertEqual(sent[-1][1], run.RESUME[:30])
        self.assertEqual(
            [(s["prompt"], s["first_turn"], s["turns"]) for s in collected.call_args.kwargs["stages"]],
            [("one", 1, 1), ("two", 2, 3)],
        )


class Expand(unittest.TestCase):
    def test_a_path_in_a_shell_variable(self):
        self.assertEqual(
            grade.expand("P=/x/design-patterns; cat $P/SKILL.md; ls ${P}/patterns $PATH"),
            "P=/x/design-patterns; cat /x/design-patterns/SKILL.md; ls /x/design-patterns/patterns $PATH",
        )
        self.assertEqual(grade.expand("ls /x/design-patterns"), "ls /x/design-patterns")


class Cases(unittest.TestCase):
    def test_each_expectation_has_one_check(self):
        for ev in cases.load().values():
            if ev["name"] in grade.CHECKS:
                with self.subTest(eval=ev["name"]):
                    self.assertEqual(len(ev["expectations"]), len(grade.CHECKS[ev["name"]]))


if __name__ == "__main__":
    unittest.main()

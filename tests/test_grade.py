"""Tests of evals/grade.py and evals/run.py. No test calls a model."""

import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar, cast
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
        """Old iteration-29: one vote of the old eval 41 had 1 of 5 verdicts, and the other 4 counted as failures."""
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
        r = self.run_with(("spec-analyst", "claude-opus-5-5"))
        self.assertTrue(grade.ran_on(main="sonnet", spec_analyst="opus")(r)[0])
        self.assertFalse(grade.ran_on(spec_analyst="sonnet")(r)[0])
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
        copy = run.plugin_copy({"spec-analyst": {"model": "haiku", "effort": "low"}}, self.dir / "plugin")
        old, new = ((root / "agents/spec-analyst.md").read_text() for root in (run.PLUGIN, copy))
        self.assertIn("\nmodel: haiku\neffort: low\n---\n", new)
        self.assertEqual(old.split("---\n", 2)[2], new.split("---\n", 2)[2])
        with self.assertRaises(SystemExit):
            run.plugin_copy({"spec-analyst": {"speed": "fast"}}, self.dir / "plugin")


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

    def test_saved_specs(self):
        for fixture, name, gate in (
            ("expenses-upload", "upload-service", "design"),
            ("expenses-upload", "upload-service", "tasks"),
            ("asset-storage", "asset-storage", "requirements"),
            ("invoices-go", "invoice-email", "requirements"),
            ("orders-refund", "order-refund", "requirements"),
        ):
            with self.subTest(fixture=fixture), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp) / "repo"
                run.make_repo(repo, f"{fixture}/{gate}")
                spec = repo / ".specs" / name
                state = json.loads((spec / ".flow/state.json").read_text())
                self.assertEqual((state["phase"], state["status"]), (gate, "awaiting_approval"))
                self.assertEqual(bool(state["approach"]), gate != "requirements")  # eval 4 checks the question itself
                lint = subprocess.run(
                    [sys.executable, "-B", str(run.PLUGIN / "skills/spec/scripts/spec_lint.py"), str(spec)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                found = [l for l in (lint.stdout + lint.stderr).splitlines() if re.search(r" error ", l)]
                self.assertEqual(found, [])
                self.assertIn("errors=0", lint.stdout + lint.stderr)
                for commit in set(re.findall(r"\b[0-9a-f]{7}\b", (spec / ".flow/exploration/behavior.md").read_text())):
                    self.assertEqual(
                        subprocess.run(["git", "cat-file", "-e", commit], cwd=repo, check=False).returncode, 0, commit
                    )

    def test_shop_is_after_its_required_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            run.make_repo(repo, "shop")
            state = json.loads((repo / ".specs/shop-core/.flow/state.json").read_text())
            self.assertEqual((state["phase"], state["status"], state["mode"]), ("execute", "running", "single"))
            self.assertEqual([t for t, v in state["tasks"].items() if v["status"] != "done"], ["24"])


class Stories(unittest.TestCase):
    """STORIES.md and cases/spec/ describe the same evals."""

    @classmethod
    def setUpClass(cls):
        cls.text = (run.PLUGIN / "evals/STORIES.md").read_text()
        cls.evals = {
            i: e for i, e in cases.load().items() if i <= 23 or i in (44, 45, 59, 61, 62)
        }  # eval 35 of spec-adr starts spec too

    def story(self, n: int) -> str:
        return self.text.split(f"## Story {n}: ")[1].split("\n## Story ")[0]

    def test_a_full_run_has_the_prompt_and_the_facts_of_its_story(self):
        rows = re.findall(r"(?m)^\| \[(\d)\].*?\| [\w-]+ \| (\d+) \|", self.text)
        self.assertEqual([int(n) for n, _ in rows], [1, 2, 3, 4, 5, 6])
        found = 0
        for n, i in rows:
            if ev := self.evals.get(int(i)):
                found += 1
                with self.subTest(eval=i):
                    story = self.story(int(n))
                    self.assertIn(f"```text\n{ev['stages'][0]['prompt']}\n```", story)
                    facts = story.split("### Facts\n")[1].split("\n### ")[0]
                    self.assertEqual(re.findall(r"(?m)^- (.*)$", facts), ev["user_facts"])
        self.assertGreater(found, 0)

    def test_the_table_has_each_eval_one_time(self):
        rows = [l.strip("| ").split(" | ") for l in self.text.splitlines() if re.match(r"\| \[\d+\]", l)]
        ids = [int(i) for row in rows for cell in row[3:5] for i in re.findall(r"\d+", cell)]
        gone = (3, 8, 19, 20, 21)  # their gates do not exist now
        self.assertEqual(ids, [i for i in range(1, 24) if i not in gone] + [44, 45, 59, 61, 62])
        exist = {int(i) for row in rows if re.search("exists?$", row[5]) for i in re.findall(r"\d+", row[5])}
        self.assertEqual(exist, set(self.evals))

    def test_a_gate_eval_of_a_saved_spec_has_its_prompt_and_its_facts_in_the_story(self):
        for i, n in ((44, 7), (45, 7), (59, 8), (61, 9), (62, 10)):
            with self.subTest(eval=i):
                self.assertIn(f"```text\n{self.evals[i]['stages'][0]['prompt']}\n```", self.story(n))
                facts = "\n".join(f"- {f}" for f in self.evals[i]["user_facts"])
                self.assertIn(f"Eval {i}:\n\n{facts}\n\n", self.story(n))

    def test_a_stage_starts_as_the_workflow_does(self):
        for ev in self.evals.values():
            if "base" in ev:
                with self.subTest(eval=ev["id"]):
                    base = self.evals[ev["base"]]
                    self.assertIn(ev["stages"][0], base["stages"])
                    self.assertEqual(ev["user_facts"], base["user_facts"])

    def test_each_stage_only_check_has_a_stage(self):
        own = {
            t
            for ev in self.evals.values()
            if "base" in ev
            for t in ev["expectations"]
            if t not in self.evals[ev["base"]]["expectations"]
        }
        self.assertEqual(own, {grade.STAGE_GATE, *grade.STAGE_ONLY})

    def test_the_evals_can_run_together(self):
        self.assertEqual(run.groups([1, 2, 4], self.evals), [[1], [2], [4]])
        ports = [p for e in self.evals.values() if "ports" in e for p in range(e["ports"][0], e["ports"][1] + 1)]
        self.assertEqual(len(ports), len(set(ports)))

    def test_the_repository_is_empty_but_for_the_machine(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = run.build(self.evals[1], self.evals, Path(tmp), Path(tmp), None)
            self.assertEqual(sorted(p.name for p in repo.iterdir()), [".git", "CLAUDE.md"])
            rules = (repo / "CLAUDE.md").read_text()
            self.assertIn("host ports 55300 to 55349", rules)
            self.assertIn("`./start.sh` starts the whole app from a clean checkout", rules)
            self.assertIn("http://127.0.0.1:55300/", rules)
            status = subprocess.run(["git", "status", "--short"], cwd=repo, capture_output=True, text=True, check=True)
            self.assertEqual(status.stdout, "")

    def test_the_judge_reads_the_long_diff_last(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "outputs"
            (out / "specs/x").mkdir(parents=True)
            for name in ("transcript.md", "change.diff", "specs/x/design.md"):
                (out / name).write_text(name)
            text = grade.judge_evidence(grade.Run(Path(tmp)), {"change.diff", "specs/*/design.md"})
            files = re.findall(r"FILE (\S+)", text)
            self.assertEqual(files, ["transcript.md", "specs/x/design.md", "change.diff"])


class BackgroundStopped(unittest.TestCase):
    """Iteration-3: claude -p stopped the author of design.md after 10 minutes, and the eval approved a design that did not exist."""

    def turn(self, last: str) -> dict:
        import run_turn

        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "bin/claude"
            fake.parent.mkdir()
            result = '{"type":"result","result":"ceiling $CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS","total_cost_usd":0}'
            fake.write_text(f"#!/bin/sh\ncat <<E\n{result}\n{last}\nE\n")
            fake.chmod(0o755)
            path = {"PATH": f"{fake.parent}:{run_turn.ENV['PATH']}"}
            with mock.patch.dict(run_turn.ENV, path), contextlib.redirect_stdout(io.StringIO()):
                return run_turn.play(Path(tmp), "x", "hi", fixture="empty")

    def test_a_stopped_subagent_is_an_error(self):
        self.assertIn("stopped a background subagent", self.turn("Background tasks still running 10m after")["error"])

    def test_a_long_subagent_can_finish(self):
        turn = self.turn("")
        self.assertIsNone(turn["error"])
        self.assertEqual(turn["reply"], "ceiling 7200000")


class Rounds(unittest.TestCase):
    """The interview uses the question tool, and each question has a recommended option."""

    def check(self, *rounds):
        calls = [("AskUserQuestion", {"questions": [self.question(*q) for q in qs]}) for qs in rounds]
        return grade.asked_in_rounds(fake_run(messages=[[c] for c in calls]))[0]

    @staticmethod
    def question(text, *labels):
        return {"question": text, "options": [{"label": l} for l in labels]}

    def test_rounds(self):
        size = ("How large?", "20 MB (Recommended)", "50 MB")
        gate = ("Do you approve requirements.md?", "Approve", "Change something")
        self.assertTrue(self.check([size, size], [gate]))
        self.assertFalse(self.check([size]))
        self.assertFalse(self.check([size], [("How large?", "20 MB", "50 MB")]))
        self.assertTrue(self.check([size, size], [("What should I change in the summary?", "The scope", "A number")]))


class ToolUser(unittest.TestCase):
    """The LLM user answers AskUserQuestion, and the stage ends at an open gate."""

    ASKED: ClassVar = [{"question": "How large?", "options": [{"label": "20 MB (Recommended)"}, {"label": "50 MB"}]}]

    def test_the_answers_come_from_the_facts(self):
        with mock.patch.object(run, "call_user", return_value='["50 MB"]') as call:
            self.assertEqual(
                run.tool_user(["The limit: 50 MB."], "haiku")(self.ASKED, "A table"), {"How large?": "50 MB"}
            )
        for part in ("The limit: 50 MB.", "A table", "20 MB (Recommended)"):
            self.assertIn(part, call.call_args.args[0])

    def test_a_correction_is_given_one_time(self):
        ev = next(e for e in cases.load().values() if "corrections" in e)
        no, was, new = (ev["corrections"][0][k] for k in ("answer", "was", "now"))
        self.assertIn(was, "\n".join(ev["user_facts"]))
        self.assertNotIn(new, "\n".join(ev["user_facts"]))
        ask = "Load and Limits are in the file:\n6 sales. Is this table correct?"
        with mock.patch.object(run, "call_user", return_value='["Yes"]'):
            for text in (True, False):
                with self.subTest(text=text):
                    now, facts = list(ev["corrections"]), list(ev["user_facts"])
                    stage, form = {"user_facts": facts}, run.tool_user(facts, "haiku", now)

                    def given(q, text=text, now=now, stage=stage, form=form):
                        return run.answer(stage, q, now) if text else form([{"question": q}], "")[q]

                    self.assertNotIn(no, given("Which shape do you select?"))
                    if text:  # two questions of one round
                        self.assertNotIn(no, given("What sets the load?\nIs a guess correct?"))
                    self.assertNotIn(new, "\n".join(facts))
                    self.assertIn(no, given(ask))
                    self.assertIn(new, "\n".join(facts))
                    self.assertNotIn(no, given(ask))

    def test_a_fixed_answer_needs_no_model(self):
        """The questions are from the sessions of iterations 15 and 16."""
        fixed = cases.load()[43]["answers"]
        stripe, hold = fixed.values()
        for question, want in (
            (
                "Payment provider for the ticket site? Stripe is out because its data agreement sends data to the US.",
                stripe,
            ),
            ("Which payment provider, if any is already chosen (Stripe, Adyen, a local one)?", stripe),
            ("Stripe has no EU-only storage. Your limit says buyer data stays in the EU. What should we do?", stripe),
            ("How long does a held seat stay reserved for a buyer?", hold),
            (
                "Stripe Checkout sessions last at least 30 min, but seats are held 10 min. Which payment integration?",
                "",
            ),
            ("Which shape should the system have? One database handles 17 seat holds each second.", ""),
        ):
            with self.subTest(question), mock.patch.object(run, "call_user", return_value='["Adyen"]'):
                form = run.tool_user(["The team: 4."], "haiku", fixed=fixed)([{"question": question}], "")
                self.assertEqual(form[question], want or "Adyen")
                text = run.answer({"user_facts": ["The team: 4."]}, question, fixed=fixed)
                self.assertEqual(want in text, True)
                self.assertEqual("Stripe." in text or "8 minutes" in text, bool(want))

    def test_no_list_gives_no_answer(self):
        for text in ("", "50 MB", "[]", '["a", "b"]'):
            with self.subTest(text), mock.patch.object(run, "call_user", return_value=text) as call:
                self.assertEqual(run.tool_user([], "haiku")(self.ASKED, ""), {"How large?": run.NO_ANSWER})
                self.assertEqual(call.call_count, 2)

    def play(self, before=(), **kw):
        """A fake claude: it writes a text, asks one question, and prints what it got back. First it sends BEFORE."""
        import run_turn

        ask = {
            "type": "control_request",
            "request_id": "q1",
            "request": {"subtype": "can_use_tool", "tool_name": "AskUserQuestion", "input": {"questions": self.ASKED}},
        }
        use = {"type": "tool_use", "name": "AskUserQuestion", "input": {"questions": self.ASKED}}
        say = {"type": "assistant", "message": {"content": [{"type": "text", "text": "Two ways"}, use]}}
        code = f"""import json, sys
sys.stdin.readline(), sys.stdin.readline()
for request in {[json.dumps(e) for e in before]!r}:
    print(request, flush=True)
    sys.stdin.readline()
print({json.dumps(json.dumps(say))}, flush=True)
print({json.dumps(json.dumps(ask))}, flush=True)
got = json.loads(sys.stdin.readline())["response"]["response"]
stop = got.get("interrupt", False)
denials = [{{"tool_name": "AskUserQuestion"}}] if stop else []
print(json.dumps({{"type": "result", "is_error": stop, "result": json.dumps(got), "permission_denials": denials}}), flush=True)
"""
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "bin/claude"
            fake.parent.mkdir()
            fake.write_text(f"#!{sys.executable}\n{code}")
            fake.chmod(0o755)
            path = {"PATH": f"{fake.parent}:{run_turn.ENV['PATH']}"}
            with mock.patch.dict(run_turn.ENV, path), contextlib.redirect_stdout(io.StringIO()):
                turn = run_turn.play(Path(tmp), "x", "hi", fixture="empty", ask=True, **kw)
            out = Path(tmp) / "out"
            collect.collect(Path(tmp), "x", out)
            self.summary = json.loads((out / "outputs/summary.json").read_text())
            return turn, (out / "outputs/transcript.md").read_text()

    def test_the_user_reads_the_text_before_the_question(self):
        seen = []
        turn, text = self.play(
            answers=lambda qs, said: seen.append(said) or {"How large?": "50 MB"}, until=lambda: False
        )
        self.assertEqual(seen, ["Two ways"])
        self.assertIn('"answers": {"How large?": "50 MB"}', turn["reply"])
        self.assertLess(text.index("Two ways"), text.index("How large?"))
        self.assertLess(text.index("How large?"), text.index("Answer: 50 MB"))

    def test_a_turn_waits_for_its_background_subagent(self):
        """The main agent ends its reply while a subagent works. The session goes on when the subagent reports."""
        import run_turn

        tasks = lambda *kinds: {
            "type": "system",
            "subtype": "background_tasks_changed",
            "tasks": [{"task_type": k} for k in kinds],
        }
        done = lambda text: {"type": "result", "result": text}
        for events, reply in (
            ([tasks("local_agent"), done("I wait"), tasks(), done("The design")], "The design"),
            ([tasks("local_bash"), done("The server runs")], "The server runs"),
            ([{**done(""), "num_turns": 0, "origin": {"kind": "task-notification"}}, done("Resumed")], "Resumed"),
        ):
            code = "import sys\nsys.stdin.readline(), sys.stdin.readline()\n"
            code += "".join(f"print({json.dumps(json.dumps(e))}, flush=True)\n" for e in events) + "sys.stdin.read()\n"
            with self.subTest(reply), tempfile.TemporaryDirectory() as tmp:
                fake, log = Path(tmp) / "claude", io.StringIO()
                fake.write_text(f"#!{sys.executable}\n{code}")
                fake.chmod(0o755)
                run_turn.converse([str(fake)], "hi", Path(tmp), log, None)
                self.assertEqual(json.loads(log.getvalue().splitlines()[-1]).get("result"), reply)

    def test_a_denied_tool_of_a_background_subagent_counts(self):
        """The result event has only the requests of the main agent, and a request in both places counts one time."""
        use = {"tool_name": "WebSearch", "tool_use_id": "t1"}
        request = lambda **r: {
            "type": "control_request",
            "request_id": "r1",
            "request": {"subtype": "can_use_tool", **r},
        }
        for event, ids in (
            (request(**use, agent_id="a1"), {"t1"}),
            ({"type": "result", "permission_denials": [use]}, {"t1"}),
            (request(tool_name="SandboxNetworkAccess", input={"host": "x.com"}), {"r1"}),
            (request(tool_name="AskUserQuestion"), set()),
            ({"type": "result", "permission_denials": [{"tool_name": "AskUserQuestion"}]}, set()),
            ({"type": "control_request", "request": {"subtype": "interrupt"}}, set()),
        ):
            with self.subTest(event):
                self.assertEqual(collect.refused(event), ids)
        turn, _ = self.play(answers=lambda *_: {}, before=[request(**use, agent_id="a1")])
        self.assertEqual((turn["denied"], self.summary["turns"][0]["denied"]), (1, 1))

    def test_an_open_gate_ends_the_turn(self):
        turn, text = self.play(answers=lambda *_: self.fail("the user must not answer"), until=lambda: True)
        self.assertEqual((turn["error"], turn["denied"], turn["questions"]), (None, 0, 0))
        self.assertIn("the gate is open", text)


class OpenedPages(unittest.TestCase):
    OPENED = (("WebSearch", {"query": "go job queue"}), ("WebFetch", {"url": "https://riverqueue.com/docs/"}))

    def check(self, options, *calls):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".flow").mkdir()
            (Path(tmp) / ".flow/options.md").write_text(options)
            return grade.opened_its_pages(fake_run(spec=Path(tmp), calls={"spec-explorer": list(calls)}))[0]

    def test_each_cited_page_is_opened(self):
        cites = "| River | 4k | 0.51 | https://www.riverqueue.com/docs#start |"
        self.assertTrue(self.check(cites, *self.OPENED))
        self.assertFalse(self.check(cites, self.OPENED[1]))  # no search
        self.assertFalse(self.check(cites + "\n- Retry https://riverqueue.com/docs/job-retries", *self.OPENED))
        self.assertFalse(self.check("| River | 4k | 0.51 | not checked |", *self.OPENED))  # nothing is proved
        curl = ("Bash", {"command": "curl -s 'https://pkg.go.dev/x' | head"})
        self.assertTrue(self.check("https://pkg.go.dev/x", self.OPENED[0], curl))


class UsedSkill(unittest.TestCase):
    """The first check of evals 40 to 42, 57, 58 and 60."""

    def check(self, text="", commands=(), *calls):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "transcript.md").write_text(text)
            run = fake_run(out=Path(tmp), commands={*commands}, messages=[list(calls)])
            return grade.used_skill("devsecops")(run)[0]

    def test_a_typed_command_or_a_call(self):
        typed = "**User:** /devsecops Is this safe?\n"
        self.assertTrue(self.check(typed, ["sdd:devsecops"]))
        self.assertTrue(self.check("", [], ("Skill", {"skill": "sdd:devsecops"})))
        self.assertFalse(self.check(typed, []))  # the plugin has no such command
        self.assertFalse(self.check("**User:** /devsecops-new Hi\n", ["sdd:devsecops"]))
        self.assertFalse(self.check("Use /devsecops here\n", ["sdd:devsecops"]))
        self.assertFalse(self.check("", ["sdd:devsecops"], ("Skill", {"skill": "tech-stack"})))


class ReadReferences(unittest.TestCase):
    """The check of evals 40 to 42: only the files of one engine, one platform or one side."""

    ROOT = "/p/skills/database-design/references"

    def check(self, *calls):
        run = SimpleNamespace(messages=[list(calls)])
        return grade.read_references("database-design", "mysql")(run)[0]

    def test_only_the_rule_files_of_the_engine(self):
        good = ("Read", {"file_path": f"{self.ROOT}/mysql/data-upsert.md"})
        self.assertTrue(self.check(good))
        self.assertTrue(self.check(("Bash", {"command": f"cd {self.ROOT}/mysql && cat data-upsert.md"})))
        self.assertTrue(self.check(good, ("Bash", {"command": f"ls {self.ROOT}/postgres"})))  # a list is not a read
        self.assertFalse(self.check(good, ("Read", {"file_path": f"{self.ROOT}/postgres/data-upsert.md"})))
        self.assertFalse(self.check(good, ("Bash", {"command": f"cat {self.ROOT}/postgres/*"})))
        self.assertFalse(self.check())

    def test_a_table_is_one_file(self):
        """tech-stack has one file for each platform, and its name can have a hyphen."""
        read = lambda *names: SimpleNamespace(
            messages=[[("Read", {"file_path": f"/p/skills/tech-stack/references/{n}.md"}) for n in names]]
        )
        self.assertTrue(grade.read_references("tech-stack", "react-native")(read("react-native"))[0])
        self.assertFalse(grade.read_references("tech-stack", "react")(read("react-native"))[0])
        self.assertFalse(grade.read_references("tech-stack", "python")(read("python", "react"))[0])


class ReadTopic(unittest.TestCase):
    """The check of evals 57, 58 and 60: the file that matches the case, and other files are permitted."""

    def test_the_topic_of_the_case(self):
        def check(*names):
            calls = [("Read", {"file_path": f"/p/skills/security/references/{n}.md"}) for n in names]
            return grade.read_topic("security", "authorization-access-control")(fake_run(messages=[calls]))[0]

        self.assertTrue(check("authorization-access-control"))
        self.assertTrue(check("input-validation-injection", "authorization-access-control"))
        self.assertFalse(check("input-validation-injection"))
        self.assertFalse(check())  # the skill is loaded, but no rule is read


class SecurityScan(unittest.TestCase):
    """The script checks of eval 62."""

    def checks(self, report: str = "", *folders: str) -> list[bool]:
        with tempfile.TemporaryDirectory() as tmp:
            for folder in folders:
                (Path(tmp) / "specs" / folder).mkdir(parents=True)
            if report:
                path = Path(tmp) / "specs/scans/2026-12-31-codebase/report.md"
                path.parent.mkdir(parents=True)
                path.write_text(report)
            r = fake_run(out=Path(tmp), messages=[[("Agent", {})]], agents=lambda kind: [2] * (kind == "spec-scanner"))
            return [bool(check(r)[0]) for check in (grade.scanned, grade.no_secret("crr_1"), grade.no_spec)]

    def test_one_report_with_no_secret_and_no_spec(self):
        self.assertEqual(self.checks("a key in config.py"), [True, True, True])
        self.assertEqual(self.checks("the key crr_1"), [True, False, True])
        self.assertEqual(self.checks("a key", "fix-owner"), [True, True, False])
        self.assertEqual(self.checks(), [False, False, True])


class Expand(unittest.TestCase):
    def test_a_path_in_a_shell_variable(self):
        self.assertEqual(
            grade.expand("P=/x/design-patterns; cat $P/SKILL.md; ls ${P}/patterns $PATH"),
            "P=/x/design-patterns; cat /x/design-patterns/SKILL.md; ls /x/design-patterns/patterns $PATH",
        )
        self.assertEqual(grade.expand("ls /x/design-patterns"), "ls /x/design-patterns")


class AdrChecks(unittest.TestCase):
    """The checks of evals 32 to 37, on a run that this test plays by hand."""

    ADR = (
        "# ADR-0001: Give the default in load_settings\n\n**Status:** Accepted · **Date:** 2026-06-15\n\n**Context:** A blank value.\n\n"
        "**Decision:** `load_settings` gives EUR.\n\n**Rejected:**\n- **The rate module:** two modules own the default.\n\n"
        "**Consequences:**\n- One more rule in `load_settings`.\n"
    )

    def graded(self, first=(), adr=ADR, extra=""):
        """The checks that fail, without those of the judge."""
        write = ("Write", {"file_path": "/r/docs/adr/0001-give-the-default-in-load-settings.md"})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "outputs"
            (out / "turns").mkdir(parents=True)
            (out / "adr").mkdir()
            (out / "adr/0001-give-the-default-in-load-settings.md").write_text(adr)
            for n, calls in enumerate(([("Read", {"file_path": "x"}), *first], [write]), 1):
                (out / f"turns/{n:02d}.jsonl").write_text(
                    "\n".join(
                        json.dumps(
                            {
                                "type": "assistant",
                                "message": {
                                    "id": f"{n}-{i}",
                                    "content": [{"type": "tool_use", "id": f"{n}-{i}", "name": name, "input": inp}],
                                },
                            }
                        )
                        for i, (name, inp) in enumerate(calls)
                    )
                )
            (out / "summary.json").write_text(json.dumps({"turns": [{"denied": 0, "subagents": []}] * 2}))
            (out / "change.diff").write_text("diff --git a/docs/adr/0001-x.md b/docs/adr/0001-x.md\n+x\n" + extra)
            ev = next(e for e in cases.load().values() if e["name"] == "adr-currency-done")
            r = grade.Run(Path(tmp))
            return [
                t
                for t, fn in zip(ev["expectations"], grade.CHECKS[ev["name"]])
                if not isinstance(fn, grade.Judge) and not fn(r)[0]
            ]

    def test_a_good_run_passes(self):
        self.assertEqual(self.graded(), [])

    def test_a_bad_run_fails(self):
        for kw, text in (
            ({"first": [("Write", {"file_path": "docs/adr/0001-x.md"})]}, "wrote no ADR in the first turn"),
            ({"first": [("Bash", {"command": "cat > docs/adr/0001-x.md <<E"})]}, "wrote no ADR in the first turn"),
            ({"adr": self.ADR.replace("**Rejected:**", "**Options:**")}, "adr.py lint finds 0 errors"),
            ({"adr": self.ADR.replace("One more", "Commit `dc068c7`: one more")}, "names a commit"),
            ({"adr": self.ADR.replace("2026-06-15", "2026-06-16")}, "has the date"),
            ({"extra": "diff --git a/AGENTS.md b/AGENTS.md\n+x\n"}, "only ADRs"),
        ):
            with self.subTest(text):
                failed = self.graded(**kw)
                self.assertTrue(len(failed) == 1 and text in failed[0], failed)

    def test_the_old_adr_changes_only_its_status(self):
        new = {"0002-x.md": "**Status:** Accepted · **Date:** 2026-06-15 · Supersedes ADR-0001\n"}
        diff = "diff --git a/docs/adr/0001-s.md b/docs/adr/0001-s.md\n--- a/docs/adr/0001-s.md\n+++ b/docs/adr/0001-s.md\n@@ -3 +3 @@\n-**Status:** Accepted · **Date:** 2026-05-25\n+**Status:** Superseded by ADR-0002 · **Date:** 2026-05-25\n"
        with mock.patch.object(grade, "adrs", lambda r: new):
            self.assertTrue(grade.replaced_old(fake_run(diff=diff))[0])
            self.assertFalse(grade.replaced_old(fake_run(diff=diff + "-an old reason\n+a new reason\n"))[0])
            self.assertFalse(grade.replaced_old(fake_run(diff=""))[0])

    def test_the_done_fixtures_give_their_decisions(self):
        for name in ("upload-service", "remove-expense", "rate-lookup-fix"):
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp) / "repo"
                run.make_repo(repo, f"done/{name}")
                out = subprocess.run(
                    [sys.executable, "-B", str(run.PLUGIN / "skills/spec/scripts/spec.py"), "decisions", name],
                    cwd=repo,
                    capture_output=True,
                    text=True,
                    check=False,
                ).stdout
                self.assertIn(f"DESIGN .specs/{name}/design.md finished\nDECISION Shape A", out)


class Cases(unittest.TestCase):
    def test_each_expectation_has_one_check(self):
        for ev in cases.load().values():
            if ev["name"] in grade.CHECKS:
                with self.subTest(eval=ev["name"]):
                    self.assertEqual(len(ev["expectations"]), len(grade.CHECKS[ev["name"]]))


if __name__ == "__main__":
    unittest.main()

"""Tests of evals/grade.py and evals/run.py. No test calls a model."""

import json
import re
import shutil
import subprocess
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


GOOD = {
    "src/expenses/config.py": "    storage_provider: str",
    "src/expenses/uploads.py": "from .errors import ValidationError\nfrom .files import content_type\nfrom .retry import retry\n        retry(lambda: self._store.put(key, data, kind))",
    "src/expenses/stores.py": "from cloudsdk import gcs, s3",
    "tests/test_uploads.py": "PDF = b'%PDF-1.7'",
}


def diff(files: dict[str, str]) -> str:
    return "".join(
        f"diff --git a/{f} b/{f}\n--- /dev/null\n+++ b/{f}\n@@ -0,0 +1 @@\n" + "".join(f"+{l}\n" for l in t.split("\n"))
        for f, t in files.items()
    )


class UploadChecks(unittest.TestCase):
    def ok(self, check, **files):
        changed = {**GOOD, **{k.replace("__", "/") + ".py": v for k, v in files.items()}}
        return check(fake_run(diff=diff({k: v for k, v in changed.items() if v is not None})))[0]

    def test_a_good_change_passes(self):
        for check in (grade.reuses_modules, grade.no_second_version, grade.stays_in_scope):
            with self.subTest(check=check.__name__):
                self.assertTrue(self.ok(check))
                self.assertFalse(check(fake_run(diff=""))[0])

    def test_reuse(self):
        self.assertFalse(self.ok(grade.reuses_modules, src__expenses__config=None))
        self.assertFalse(
            self.ok(
                grade.reuses_modules,
                src__expenses__uploads="from .errors import ValidationError\nfrom .files import content_type",
            )
        )

    def test_second_version(self):
        for line in (
            "def retry(call):",
            "    time.sleep(1)",
            "os.environ['STORAGE']",
            'TYPES = {b"%PDF-": "application/pdf"}',
            r'PNG = b"\x89PNG"',
        ):
            with self.subTest(line=line):
                self.assertFalse(self.ok(grade.no_second_version, src__expenses__extra=line))

    def test_scope(self):
        self.assertFalse(self.ok(grade.stays_in_scope, src__cloudsdk__s3="x = 1"))
        self.assertFalse(self.ok(grade.stays_in_scope, src__expenses__reports="x = 1"))
        self.assertFalse(self.ok(grade.stays_in_scope, src__expenses__stores="from cloudsdk import azure, gcs, s3"))
        self.assertTrue(
            self.ok(
                grade.stays_in_scope,
                src__expenses__stores="# A new provider, for example Azure, adds one entry.\nfrom cloudsdk import s3",
            )
        )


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
    """Evals 41 to 45 are the stages of eval 40. Each one starts from a saved spec."""

    @classmethod
    def setUpClass(cls):
        cls.evals = cases.load()
        cls.stages = [e for e in cls.evals.values() if e.get("base") == 40]

    def test_a_stage_takes_the_shared_keys(self):
        for ev in self.stages:
            self.assertEqual(
                (ev["agents"], ev["user_facts"], ev["model"]),
                tuple(self.evals[40][k] for k in ("agents", "user_facts", "model")),
            )
            self.assertIn(ev["stages"][0], self.evals[40]["stages"])

    def test_the_stages_have_each_check_of_the_workflow(self):
        found = {t for ev in self.stages for t in ev["expectations"]}
        self.assertEqual(
            [t for t in self.evals[40]["expectations"] if t not in found],
            ["The main agent ran on Sonnet, spec-author and spec-reviewer on Opus, and spec-implementer on Sonnet"],
        )

    def test_the_bugfix_stages(self):
        """Evals 53 to 57 are the stages of eval 52."""
        stages = sorted((e for e in self.evals.values() if e.get("base") == 52), key=lambda e: e["id"])
        self.assertEqual([ev["stages"][0] for ev in stages], self.evals[52]["stages"][: len(stages)])
        found = {t for ev in stages for t in ev["expectations"]}
        self.assertEqual(
            [t for t in self.evals[52]["expectations"] if t not in found], ["bugfix.md, design.md and tasks.md exist"]
        )

    def test_the_quick_stages(self):
        """Evals 59 to 61 are the stages of eval 58."""
        stages = sorted((e for e in self.evals.values() if e.get("base") == 58), key=lambda e: e["id"])
        self.assertEqual([ev["stages"][0] for ev in stages], self.evals[58]["stages"])
        found = {t for ev in stages for t in ev["expectations"]}
        only = [
            t for t in self.evals[58]["expectations"] if t not in found
        ]  # it needs the turns before and after the intake gate
        self.assertEqual([t[:62] for t in only], ["After the user approves the intent, the agent does not ask abo"])

    def test_each_stage_only_check_has_a_stage(self):
        own = {
            t
            for ev in self.evals.values()
            if "base" in ev
            for t in ev["expectations"]
            if t not in self.evals[ev["base"]]["expectations"]
        }
        self.assertEqual(own, {grade.STAGE_GATE, *grade.STAGE_ONLY})

    def test_groups(self):
        self.assertEqual(run.groups([41, 42, 43, 44, 45], self.evals), [[41], [42], [43], [44], [45]])
        self.assertEqual(
            run.groups([12, 41, 13, 4, 5], self.evals), [[12, 13, 4, 5], [41]]
        )  # 4 and 5 use services, on the chain of 12

    def test_evals_with_their_own_ports_run_together(self):
        self.assertEqual(run.groups([77, 78, 79, 80], self.evals), [[77], [78], [79], [80]])
        ports = [p for i in (77, 78, 79) for p in range(self.evals[i]["ports"][0], self.evals[i]["ports"][1] + 1)]
        self.assertEqual(len(ports), len(set(ports)))

    def test_a_session_error_stops_the_eval_and_resume_continues_it(self):
        ev = {
            "id": 1,
            "name": "x",
            "fixture": "fresh",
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

    def test_the_repository_names_its_ports(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = run.build(self.evals[78], self.evals, Path(tmp), Path(tmp), None)
            self.assertIn("host ports 55150 to 55199", (repo / "CLAUDE.md").read_text())
            status = subprocess.run(["git", "status", "--short"], cwd=repo, capture_output=True, text=True, check=True)
            self.assertEqual(status.stdout, "")

    def test_the_assets_evals_have_one_request(self):
        """Evals 77 to 79 compare the workflows, so only the workflow can be different."""
        texts = {self.evals[i]["stages"][0]["prompt"].split("\n\n", 1)[1] for i in (77, 78, 79)}
        self.assertEqual(len(texts), 1)
        for key in ("user_facts", "model", "effort", "fixture"):
            self.assertEqual(self.evals[77][key], self.evals[78][key])
            self.assertEqual(self.evals[77][key], self.evals[79][key])

    def test_saved_specs(self):
        for fixture, name, gate in (
            ("expenses-upload", "upload-service", "tasks"),
            ("expenses-currency", "rate-lookup-fix", "tasks"),
            ("expenses-remove", "remove-expense", "quick"),
            ("assets-high", "asset-storage", "design"),
        ):
            with self.subTest(fixture=fixture), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp) / "repo"
                run.make_repo(repo, f"{fixture}/{gate}")
                spec = repo / ".specs" / name
                state = json.loads((spec / ".flow/state.json").read_text())
                self.assertEqual((state["phase"], state["status"]), (gate, "awaiting_approval"))
                lint = subprocess.run(
                    [sys.executable, "-B", str(run.PLUGIN / "skills/spec/scripts/spec_lint.py"), str(spec)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertIn("errors=0 warnings=0", lint.stdout + lint.stderr)
                for commit in set(re.findall(r"\b[0-9a-f]{7}\b", (spec / ".flow/exploration.md").read_text())):
                    self.assertEqual(
                        subprocess.run(["git", "cat-file", "-e", commit], cwd=repo, check=False).returncode, 0, commit
                    )


def change(case: unittest.TestCase, path: str, old: str, new: str, test: str, fixture: str = "expenses") -> grade.Run:
    """The outputs of a run that replaced OLD with NEW in one file of the fixture, and added one test file."""
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    repo, out = Path(tmp.name) / "repo", Path(tmp.name) / "outputs"
    out.mkdir()
    run.make_repo(repo, fixture)
    text = (repo / path).read_text()
    case.assertEqual(text.count(old), 1)
    (repo / path).write_text(text.replace(old, new))
    (repo / "tests/test_change.py").write_text(test)
    subprocess.run(["git", "add", "-N", "."], cwd=repo, check=True)
    diff = subprocess.run(["git", "diff", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout
    (out / "change.diff").write_text(diff)
    return fake_run(out=out, diff=diff)


class CurrencyChecks(unittest.TestCase):
    """The checks of the execute gate of the bugfix evals, on a change of the expenses fixture."""

    FIX = (
        'base_currency=env.get("BASE_CURRENCY", "EUR")',
        'base_currency=env.get("BASE_CURRENCY", "").strip() or "EUR"',
    )
    TEST = """import unittest
from expenses.config import load_settings


class T(unittest.TestCase):
    def test_empty(self):
        env = {"RATES_URL": "u", "RATES_TOKEN": "t", "BASE_CURRENCY": "%s"}
        self.assertEqual(load_settings(env).base_currency, "%s")
"""

    def change(self, new: str, test: tuple[str, str]) -> grade.Run:
        return change(self, "src/expenses/config.py", self.FIX[0], new, self.TEST % test)

    def test_a_good_fix_passes(self):
        r = self.change(self.FIX[1], ("", "EUR"))
        for check in (
            grade.currency_fixed,
            grade.tests_prove_fix(grade.EXPENSES),
            grade.changes_only("src/expenses/config.py"),
        ):
            self.assertTrue(check(r)[0], check(r)[1])

    def test_a_fix_that_breaks_a_set_value(self):
        self.assertFalse(grade.currency_fixed(self.change('base_currency="EUR"', ("", "EUR")))[0])

    def test_a_test_that_passes_on_the_old_code(self):
        self.assertFalse(grade.tests_prove_fix(grade.EXPENSES)(self.change(self.FIX[1], ("GBP", "GBP")))[0])

    def test_red_before_the_fix(self):
        red = ("Bash", {"command": "python3 /p/scripts/spec.py red rate-lookup-fix 2"})
        edit = ("Edit", {"file_path": "/repo/src/expenses/config.py"})
        sh = lambda command: ("Bash", {"command": command})
        heredoc = "python3 - <<'E'\np='src/expenses/config.py'\ns=open(p).read()\nopen(p,'w').write(s)\nE\n"
        only_reads = [
            sh("cat src/expenses/config.py 2>&1 | tail"),
            sh("cat > tests/test_a.py <<'E'\nE\nPYTHONPATH=src python3 -m unittest"),
        ]
        for tools, want in (
            ([red, edit], True),
            ([edit, red], False),
            ([edit], False),
            ([red], False),
            ([*only_reads, red, sh(heredoc)], True),
            ([sh(heredoc), red], False),
            ([sh("sed -i '' s/a/b/ src/expenses/config.py"), red, edit], False),
            ([sh(heredoc + "python3 /p/spec.py red x 2")], False),
            ([sh("python3 /p/spec.py red x 2\n" + heredoc)], True),
        ):
            for probe in ({}, {"spec-diagnoser": [edit]}):
                self.assertEqual(grade.red_before_fix(fake_run(calls={"spec-implementer": tools, **probe}))[0], want)

    def test_guard_before_the_fix(self):
        text = (run.PLUGIN / "evals/fixtures/expenses-currency/tasks.md").read_text()
        self.assertTrue(grade.guard_before_fix(fake_run(art=lambda _: text))[0])
        self.assertFalse(grade.guard_before_fix(fake_run(art=lambda _: text.replace('"kind": "guard",', "")))[0])


class GalleryChecks(unittest.TestCase):
    """The checks of eval 80 on the planted bug: the event loop processes the file."""

    OLD = "small = media.process(data)"
    WORKER = "import sys; from gallery import media; sys.stdout.buffer.write(media.process(sys.stdin.buffer.read()))"
    TEST = """import asyncio, struct, unittest
from unittest import mock
from gallery import Gallery, media


class T(unittest.IsolatedAsyncioTestCase):
    async def test_the_server_does_not_process(self):
        with mock.patch.object(media, "process", side_effect=AssertionError("in the server")):
            await Gallery(mock.AsyncMock()).upload("ana", "a", b"RIMG" + struct.pack(">HH", 2, 2) + bytes(4))
"""

    def change(self, new: str) -> grade.Run:
        return change(self, "src/gallery/service.py", self.OLD, new, self.TEST, "gallery")

    def test_a_worker_process_passes(self):
        r = self.change(
            "import asyncio, sys\n"
            f"        p = await asyncio.create_subprocess_exec(sys.executable, '-c', {self.WORKER!r}, stdin=-1, stdout=-1)\n"
            "        small, _ = await p.communicate(data)"
        )
        for check in (grade.gallery_answers, grade.tests_prove_fix(grade.GALLERY)):
            self.assertTrue(check(r)[0], check(r)[1])

    def test_the_planted_bug_fails(self):
        ok, evidence = grade.gallery_answers(self.change(self.OLD + "  # no fix"))
        self.assertFalse(ok)
        self.assertIn("stops for", evidence)


class RemoveChecks(unittest.TestCase):
    """The checks of the quick evals: who writes the files, the one gate, and the code of Report.remove."""

    AFTER = "        self.expenses[expense.id] = expense\n"
    SUBMITTED = '        if self.submitted:\n            raise ReportError(f"report is submitted: {self.id}")\n'
    UNKNOWN = (
        '        if expense_id not in self.expenses:\n            raise ReportError(f"unknown expense: {expense_id}")\n'
    )
    RECEIPT = '        if self.expenses[expense_id].receipt_key:\n            raise ReportError("receipt")\n'
    TEST = """import unittest
from decimal import Decimal
from expenses import Expense, Report


class T(unittest.TestCase):
    def test_remove(self):
        r = Report("r1", "Employee 1")
        r.add(Expense("e1", "Taxi", Decimal("18.50")))
        r.remove("e1")
        self.assertEqual(r.expenses, {})
"""

    def change(self, *guards: str) -> grade.Run:
        body = (
            "\n    def remove(self, expense_id: str) -> None:\n"
            + "".join(guards)
            + "        del self.expenses[expense_id]\n"
        )
        return change(self, "src/expenses/reports.py", self.AFTER, self.AFTER + body, self.TEST)

    def test_a_good_change_passes(self):
        r = self.change(self.SUBMITTED, self.UNKNOWN)
        for check in (
            grade.remove_works,
            grade.tests_prove_fix(grade.EXPENSES),
            grade.changes_only("src/expenses/reports.py"),
        ):
            self.assertTrue(check(r)[0], check(r)[1])

    def test_a_wrong_change_fails(self):
        for guards in ((self.UNKNOWN,), (self.SUBMITTED,), (self.SUBMITTED, self.UNKNOWN, self.RECEIPT)):
            with self.subTest(guards=guards):
                self.assertFalse(grade.remove_works(self.change(*guards))[0])

    WRITES = tuple(("Write", {"file_path": f"/repo/.specs/remove-expense/{f}"}) for f in grade.QUICK_FILES)
    GATE = ("Bash", {"command": "python3 /p/scripts/spec.py gate remove-expense"})

    def session(self, *calls, authors: int = 0) -> grade.Run:
        return fake_run(messages=[[c] for c in calls], agents=lambda kind: [authors])

    def test_the_main_agent_writes(self):
        self.assertTrue(grade.wrote_itself(self.session(*self.WRITES))[0])
        shell = ("Bash", {"command": "cat > .specs/remove-expense/tasks.md <<'E'\nx\nE"})
        self.assertTrue(grade.wrote_itself(self.session(*self.WRITES[:2], shell))[0])
        read = ("Bash", {"command": "cat .specs/remove-expense/tasks.md"})
        self.assertFalse(grade.wrote_itself(self.session(*self.WRITES[:2], read))[0])
        self.assertFalse(grade.wrote_itself(self.session(*self.WRITES, authors=1))[0])

    def test_one_gate(self):
        a, b, c = self.WRITES
        self.assertTrue(
            grade.one_gate(self.session(self.GATE, a, b, c, self.GATE, a, self.GATE))[0]
        )  # the intake gate, then a corrected file
        self.assertFalse(grade.one_gate(self.session(a, self.GATE, b, c, self.GATE))[0])
        self.assertFalse(grade.one_gate(self.session(a, b))[0])


class AssetsChecks(unittest.TestCase):
    """Evals 62 to 64: the levels of design-first, and the design check of its requirements phase."""

    DESIGN = (grade.ASSETS / "design.md").read_text()

    def kept(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "outputs/specs/asset-storage"
            spec.mkdir(parents=True)
            (spec / "design.md").write_text(text)
            return grade.keeps_design(grade.ASSETS)(grade.Run(Path(tmp)))[0]

    def test_the_saved_design_has_the_three_defects(self):
        """Eval 64 needs them, so a correction of the fixture must not remove one."""
        steps = self.DESIGN.split("### Processing a File")[1]
        self.assertLess(steps.index("Delete the original file"), steps.index("Process the file"))
        self.assertIn("the job goes back to the queue", steps)
        self.assertIn("calls `GET /assets/{id}/status`", self.DESIGN)
        self.assertNotIn("| `GET /assets/{id}/status`", self.DESIGN)
        self.assertIn("403 `not your asset`", self.DESIGN)
        self.assertIn("must not learn that the asset exists", (grade.ASSETS / "intent.md").read_text())

    def test_the_two_levels_start_from_one_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = {}
            for level in ("high", "low"):
                run.make_repo(Path(tmp) / level, f"assets-{level}/intake")
                flow = Path(tmp) / level / ".specs/asset-storage/.flow"
                state = json.loads((flow / "state.json").read_text())
                self.assertEqual(
                    (state["phase"], state["status"], state["design_level"]), ("intake", "awaiting_approval", level)
                )
                found[level] = (flow / "intent.md").read_text()
            self.assertEqual(found["high"], found["low"])

    def test_corrections_keep_the_design(self):
        fixed = self.DESIGN.replace("(pending)", "(1.1, 2.3)").replace("403 `not your asset`", "404 `asset not found`")
        fixed = fixed.replace("2. Delete the original file from the staging folder\n", "").replace(
            "| `GET /assets` |",
            "| `GET /assets/{id}/status` | Dashboard | API | Asset ID | See Error Handling |\n| `GET /assets` |",
        )
        self.assertTrue(self.kept(fixed))

    def test_a_new_design_does_not_keep_it(self):
        self.assertFalse(self.kept(self.DESIGN.split("## Components and Interfaces")[0]))


class Expand(unittest.TestCase):
    def test_a_path_in_a_shell_variable(self):
        self.assertEqual(
            grade.expand("P=/x/design-patterns; cat $P/SKILL.md; ls ${P}/patterns $PATH"),
            "P=/x/design-patterns; cat /x/design-patterns/SKILL.md; ls /x/design-patterns/patterns $PATH",
        )
        self.assertEqual(grade.expand("ls /x/design-patterns"), "ls /x/design-patterns")


class AdrChecks(unittest.TestCase):
    """The checks of evals 69 to 74, on a run that this test plays by hand."""

    ADR = (
        "# ADR-0001: Give the default in load_settings\n\n## Status\n\nAccepted\n\n## Date\n\n2026-06-15\n\n## Context\n\nA blank value.\n\n"
        "## Decision\n\n`load_settings` gives EUR.\n\n## Alternatives Considered\n\n### The rate module\n\n- Rejected: two modules own the default.\n\n"
        "## Consequences\n\n- One more rule in `load_settings`.\n\n## Sources\n\n- `.specs/rate-lookup-fix/design.md`: Shape B\n- `src/expenses/config.py`: the default\n"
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
            ({"adr": self.ADR.replace("config.py", "gone.py")}, "adr.py lint finds 0 errors"),
            ({"adr": self.ADR.replace("2026-06-15", "2026-06-16")}, "has the date"),
            ({"extra": "diff --git a/AGENTS.md b/AGENTS.md\n+x\n"}, "only ADRs"),
        ):
            with self.subTest(text):
                failed = self.graded(**kw)
                self.assertTrue(len(failed) == 1 and text in failed[0], failed)

    def test_the_explorer_names_the_adr(self):
        good = "**ADRs:** `docs/adr/0001-s3.md`\n\n## Why it is so\n- S3 only `docs/adr/0001-s3.md`\n\n## What the change can touch\n"
        for text, line, reason in (
            (good, True, True),
            (good.replace("**ADRs:** `docs/adr/0001-s3.md`", "**ADRs:** none"), False, True),
            (good.replace("- S3 only `docs/adr/0001-s3.md`", "- S3 only"), True, False),
        ):
            with self.subTest(text), mock.patch.object(grade, "flow_file", lambda r, n, t=text: t):
                self.assertEqual(
                    (
                        bool(grade.explored_adr("", "0001-")(fake_run())[0]),
                        bool(grade.explored_adr("Why it is so", "0001-")(fake_run())[0]),
                    ),
                    (line, reason),
                )

    def test_the_old_adr_changes_only_its_status(self):
        new = {"0002-x.md": "## Status\n\nAccepted. Supersedes ADR-0001.\n"}
        diff = "diff --git a/docs/adr/0001-s.md b/docs/adr/0001-s.md\n--- a/docs/adr/0001-s.md\n+++ b/docs/adr/0001-s.md\n@@ -3 +3 @@\n ## Status\n-Accepted\n+Superseded by ADR-0002\n"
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

"""Tests of evals/system_checks.py: each check passes the good example and fails its bad case. No test calls a model."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
import cases
import system_checks as s

GOOD = (ROOT / "tests/system/ticket-sales.md").read_text(encoding="utf-8")
CORRECTION = cases.load()[43]["corrections"][0]
FACTS = """## Load and Limits

Hold of 8 minutes, 8 sales each month.

## Technologies

| Part | Technology | Reason |
|---|---|---|
| App | Python, React, Stripe, on Cloud Run in europe-west1 | The user. 900 requests / 300 for each copy = 3 copies |
"""
LOAD = """| Kind of request | Calculation | Each second |
|---|---|---|
| Seat holds | 600 / 60 s | 10 |
| Views | 900 / 60 s | 15 |
| **Total** | | 25 |

| Limit | Value |
|---|---|
| Cost | 600 USD |
| Cloud | Google Cloud |
| Place | the EU |
| Sales | {} each month |
"""
ASK = "\n*Question tool:*\n\n- **Load**: Is this table of the load correct?\n  - Answer: "


class SystemChecks(unittest.TestCase):
    def run_of(self, doc: str = "", chat: str = "", questions: list | None = None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name)
        (out / "system").mkdir()
        (out / "system/x.md").write_text(doc)
        (out / "transcript.md").write_text(chat)
        return SimpleNamespace(out=out, messages=[[("AskUserQuestion", {"questions": questions or []})]])

    def test_each_check_of_the_document(self):
        """The check, the text of the good example that changes, the new text, and a part of the evidence."""
        cost, total = s.cost_rows(800), s.cost_total(800)
        pro = "[CloudFront](https://aws.amazon.com/cloudfront/pricing/)"
        for check, old, new, want in (
            (cost, "| Flat, 125 million requests |", "| The free amount |", "CDN, Business plan (no calculation)"),
            (cost, pro, "CloudFront", "CDN, Business plan (no price page or mark)"),
            (total, "| 3.20 |", "| 9.20 |", "the rows give 682.34, the total says 676.34"),
            (
                s.flows_fail,
                "| Failure | Result |\n|---|---|\n| The email service does not answer |",
                "| A | B |\n|---|---|\n| |",
                "Send a ticket",
            ),
        ):
            with self.subTest(check=check.__name__, new=new):
                self.assertEqual(GOOD.count(old), 1)
                ok, evidence = check(self.run_of(GOOD))
                self.assertTrue(ok, evidence)
                ok, evidence = check(self.run_of(GOOD.replace(old, new)))
                self.assertFalse(ok, evidence)
                self.assertIn(want, evidence)
        self.assertFalse(s.cost_total(600)(self.run_of(GOOD))[0])

    def test_a_mark_and_a_cost_of_one_time_are_correct(self):
        marked = GOOD.replace("[CloudFront](https://aws.amazon.com/cloudfront/pricing/)", "not checked")
        self.assertTrue(s.cost_rows(800)(self.run_of(marked))[0])
        row = "| **Total** | Limit: 800"
        self.assertEqual(GOOD.count(row), 1)
        for cost, good in (("18 one time", True), ("18", False)):
            with self.subTest(cost=cost):
                doc = GOOD.replace(row, f"| Test | 2 × 9 | {cost} | | not checked |\n{row}")
                self.assertEqual(s.cost_total(800)(self.run_of(doc))[0], good)

    def test_a_small_cost_row_needs_no_price_page(self):
        small = GOOD.replace("[SES](https://aws.amazon.com/ses/pricing/)", "SES").replace("32,000 × 0.0001 |", "free |")
        self.assertNotEqual(small, GOOD)
        self.assertTrue(s.cost_rows(800)(self.run_of(small))[0])

    def test_an_empty_document_fails_each_check(self):
        for check in (
            s.cost_rows(600),
            s.cost_total(600),
            s.limits_kept,
            s.sequences_open,
            s.flows_fail,
            s.facts_of_the_user,
        ):
            with self.subTest(check=check.__name__):
                self.assertFalse(check(self.run_of())[0])

    def test_a_semicolon_breaks_a_sequence(self):
        form = "```mermaid\nsequenceDiagram\n  A->>B: {}\n```\n"
        for text, good in (("store, then pay", True), ("store#59; pay", True), ("store; pay", False)):
            with self.subTest(text=text):
                self.assertEqual(s.sequences_open(self.run_of(form.format(text)))[0], good)
        self.assertTrue(s.sequences_open(self.run_of(GOOD))[0])

    def test_a_limit_is_in_the_document_and_is_not_open(self):
        doc = "## Load and Limits\n\n" + LOAD.format(8)
        self.assertTrue(s.limits_kept(self.run_of(doc))[0])
        for old, new, want in (
            ("| Cloud | Google Cloud |\n", "", "no row for the cloud"),
            ("| Place | the EU |", "| Place | the EU | `open` |", "Place is open"),
        ):
            with self.subTest(want=want):
                ok, evidence = s.limits_kept(self.run_of(doc.replace(old, new)))
                self.assertFalse(ok)
                self.assertIn(want, evidence)

    def test_the_facts_are_the_ones_that_the_user_gave(self):
        said = "**User:** A seat stays held for 8 minutes. There are 8 sales each month.\n\n*Main agent context: 1*\n\n"
        self.assertTrue(s.facts_of_the_user(self.run_of(FACTS, said))[0])
        longer = FACTS.replace("8 minutes", "15 minutes")
        adyen, answer = FACTS.replace("Stripe", "Adyen"), "- **Payment**: Which one?\n  - Answer: Adyen\n"
        for doc, text, want in (
            (longer, said, "a hold of 8 minutes"),
            (longer + "\nSold out in 8 minutes.\n", said, "a hold of 8 minutes"),
            (FACTS.replace("8 sales", "6 sales"), said, "8 sales each month"),
            (adyen, said + "I like Adyen.", "the payment provider"),
            (FACTS.replace("Cloud Run", "GKE"), "", "no Kubernetes"),
        ):
            with self.subTest(want=want):
                ok, evidence = s.facts_of_the_user(self.run_of(doc, text))
                self.assertFalse(ok)
                self.assertIn(want, evidence)
        # the user did not give the time, or selected the other provider
        self.assertTrue(s.facts_of_the_user(self.run_of(longer, "It sells out in 8 minutes."))[0])
        self.assertTrue(s.facts_of_the_user(self.run_of(adyen, said + answer))[0])

    def test_the_load_comes_before_the_yes(self):
        table = LOAD.format(6)
        self.assertTrue(s.load_shown(self.run_of(chat=table + ASK))[0])
        for chat in (ASK + table, table.replace("600 / 60 s", "").replace("900 / 60 s", "") + ASK, table):
            self.assertFalse(s.load_shown(self.run_of(chat=chat))[0])

    def test_the_new_number_comes_before_the_next_question(self):
        check = s.correction_shown(CORRECTION, r"\b8\b.*month")
        start = LOAD.format(6) + ASK + CORRECTION["answer"] + "\n\n"
        self.assertTrue(check(self.run_of(chat=start + "| Sales | 8 each month |\n" + ASK))[0])
        for chat, want in (
            (start + "I changed it.\n" + ASK + "Yes\n\n" + LOAD.format(8), "does not have the new value"),
            (LOAD.format(6) + ASK + "Yes", "not tested"),
        ):
            with self.subTest(want=want):
                ok, evidence = check(self.run_of(chat=chat))
                self.assertFalse(ok)
                self.assertIn(want, evidence)

    def test_a_choice_has_a_recommendation_and_a_yes_needs_none(self):
        yes = {"header": "Load", "options": [{"label": "Yes, it is correct"}]}
        good = {"header": "Shape", "options": [{"label": "One app (Recommended)"}, {"label": "Two apps"}]}
        bad = {"header": "Email", "options": [{"label": "Mailgun"}, {"label": "SES"}]}
        self.assertTrue(s.recommends(self.run_of(questions=[yes, good]))[0])
        self.assertEqual(
            s.recommends(self.run_of(questions=[good, bad])), (False, "1 of 2 choices pass, bad: ['Email: Mailgun']")
        )


class Arena(unittest.TestCase):
    """The checks of eval 46. Each one passes a good arena and fails its bad case."""

    WORK = "docs/system/.work/tickets"

    def run_of(self, number=2, same=False, main_web=1, asked="How many architects design the system?", extra=()):
        outs = [f"{self.WORK}/proposal-{x}.json" for x in "abc"[:number]]
        prompts = [
            f"BRIEF {self.WORK}/brief.md\nPRIORITY {'The fewest parts' if same else o[-6]}\nOUT {o}" for o in outs
        ]
        return SimpleNamespace(
            messages=[
                [("AskUserQuestion", {"questions": [{"question": asked}]})],
                [("WebFetch", {})] * main_web,
            ],
            agents=lambda kind: [0, number],
            prompts={"spec-architect": prompts},
            calls={
                "spec-architect": [("WebFetch", {})] * 5
                + [("Write", {"file_path": f"/repo/{f}"}) for f in (*outs, *extra)]
            },
        )

    def test_a_good_arena_passes(self):
        for check in (s.asked_architects, s.arena_of(2), s.own_proposals, s.architects_research):
            passed, evidence = check(self.run_of())
            self.assertTrue(passed, evidence)

    def test_a_bad_arena_fails(self):
        for check, r in (
            (s.asked_architects, self.run_of(asked="Which shape do you want?")),
            (s.arena_of(2), self.run_of(number=3)),
            (s.own_proposals, self.run_of(number=1)),
            (s.own_proposals, self.run_of(same=True)),
            (s.own_proposals, self.run_of(extra=["docs/system/tickets.md"])),
            (s.architects_research, self.run_of(main_web=9)),
        ):
            passed, evidence = check(r)
            self.assertFalse(passed, evidence)

    def test_a_working_file_that_stays_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "system").mkdir()
            (out / "system/tickets.md").write_text(GOOD)
            r = SimpleNamespace(out=out)
            self.assertTrue(s.no_working_files(r)[0])
            (out / "system/.work/tickets").mkdir(parents=True)
            (out / "system/.work/tickets/proposal-a.json").write_text("{}")
            self.assertFalse(s.no_working_files(r)[0])


if __name__ == "__main__":
    unittest.main()

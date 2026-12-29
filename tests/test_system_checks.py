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
        total = s.cost_total(800)
        for check, old, new, want in (
            (s.cost_rows, "32,000 × 0.0001 |", "the free amount |", "Email, 32,000 tickets (no calculation)"),
            (s.cost_rows, "[SES](https://aws.amazon.com/ses/pricing/)", "SES", "(no price page)"),
            (s.cost_rows, "| 3.20 |", "| not checked |", "(no cost)"),
            (total, "| 3.20 |", "| 9.20 |", "the rows give 682.34, the total says 676.34"),
            (total, "Prices of 2026-12-29", "Prices of today", "date: False"),
            (s.limits_kept, "The total is 681.75 with the peak", "`open`", "bad: ['Cost']"),
            (
                s.outside_links,
                "[up to 3 days](https://docs.stripe.com/webhooks)",
                "up to 3 days",
                "up to 3 days",
            ),
            (s.reasons, "The team wants the resources in files", "The most used option", "Cloud resources"),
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

    def test_an_empty_document_fails_each_check(self):
        for check in (
            s.cost_rows,
            s.cost_total(600),
            s.limits_kept,
            s.outside_links,
            s.reasons,
            s.flows_fail,
            s.copies,
            s.facts_of_the_user,
        ):
            with self.subTest(check=check.__name__):
                self.assertFalse(check(self.run_of())[0])

    def test_the_facts_and_the_copies(self):
        self.assertTrue(s.facts_of_the_user(self.run_of(FACTS))[0])
        self.assertTrue(s.copies(self.run_of(FACTS))[0])
        for old, new, want in (
            ("Stripe", "Adyen", "Stripe"),
            ("8 minutes", "15 minutes", "a hold of 8 minutes"),
            ("Hold of 8 minutes", "Hold of 15 minutes.\n\nSold out in 8 minutes", "a hold of 8 minutes"),
            ("Cloud Run", "GKE", "no Kubernetes"),
        ):
            with self.subTest(new=new):
                ok, evidence = s.facts_of_the_user(self.run_of(FACTS.replace(old, new)))
                self.assertFalse(ok)
                self.assertIn(want, evidence)
        self.assertFalse(
            s.copies(self.run_of(FACTS.replace("900 requests / 300 for each copy = 3 copies", "40 copies")))[0]
        )

    def test_the_first_table_has_the_load_and_the_limits(self):
        table = LOAD.format(6)
        self.assertTrue(s.first_table(self.run_of(chat=table + ASK))[0])
        for chat in (
            ASK + table,
            table.replace("| Cloud | Google Cloud |\n", "") + ASK,
            table.replace("**Total**", "Other") + ASK,
        ):
            self.assertFalse(s.first_table(self.run_of(chat=chat))[0])

    def test_the_full_table_comes_again(self):
        check = s.new_table(CORRECTION)
        start = LOAD.format(6) + ASK + CORRECTION["answer"] + "\n\n"
        self.assertTrue(check(self.run_of(chat=start + LOAD.format(8) + ASK))[0])
        only_load = LOAD.format(8).split("\n\n")[0]
        for chat, want in (
            (start + only_load + "\n\nThe limits are the same.\n" + ASK, "Place"),
            (start + ASK + "Yes\n\n" + LOAD.format(8), "0 of 7 rows"),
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


if __name__ == "__main__":
    unittest.main()

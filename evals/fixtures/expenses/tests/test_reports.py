import unittest
from decimal import Decimal

from expenses import Expense, Report, ReportError


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.report = Report("r1", "Employee 1")
        self.report.add(Expense("e1", "Taxi", Decimal("18.50")))

    def test_total(self):
        self.report.add(Expense("e2", "Lunch", Decimal("11.00")))
        self.assertEqual(self.report.total(), Decimal("29.50"))

    def test_duplicate_expense(self):
        with self.assertRaisesRegex(ReportError, "duplicate expense: e1"):
            self.report.add(Expense("e1", "Taxi", Decimal("18.50")))

    def test_submit_needs_each_receipt(self):
        with self.assertRaisesRegex(ReportError, "no receipt: e1"):
            self.report.submit()
        self.report.attach_receipt("e1", "receipt-key")
        self.report.submit()
        self.assertTrue(self.report.submitted)

    def test_attach_receipt_refusals(self):
        with self.assertRaisesRegex(ReportError, "unknown expense: e9"):
            self.report.attach_receipt("e9", "receipt-key")
        self.report.attach_receipt("e1", "receipt-key")
        self.report.submit()
        with self.assertRaisesRegex(ReportError, "report is submitted: r1"):
            self.report.attach_receipt("e1", "other-key")

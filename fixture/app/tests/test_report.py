import unittest
from datetime import date
from decimal import Decimal

from lending import Book, Catalog, Library
from lending.report import fees_on, on_loan

DAY = date(2026, 3, 1)


class ReportTests(unittest.TestCase):
    def setUp(self):
        catalog = Catalog()
        catalog.add(Book("isbn-1", "Title 1", "Author 1"))
        catalog.add(Book("isbn-2", "Title 2", "Author 2"))
        self.library = Library(catalog)

    def test_fees_on_sums_one_day(self):
        loan = self.library.checkout("m1", "isbn-1", DAY)
        self.library.return_book(loan.id, date(2026, 3, 17))
        self.assertEqual(fees_on(self.library, date(2026, 3, 17)), Decimal("0.50"))

    def test_on_loan_counts_active_loans(self):
        self.library.checkout("m1", "isbn-1", DAY)
        self.assertEqual(on_loan(self.library), 1)

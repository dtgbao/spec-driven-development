import unittest
from datetime import date
from decimal import Decimal

from lending import Book, Catalog, Library, LoanError

DAY = date(2026, 3, 1)


class LoanTests(unittest.TestCase):
    def setUp(self):
        catalog = Catalog()
        for n in range(1, 6):
            catalog.add(Book(f"isbn-{n}", f"Title {n}", f"Author {n}"))
        self.library = Library(catalog)

    def test_checkout_sets_due_date(self):
        self.assertEqual(self.library.checkout("m1", "isbn-1", DAY).due, date(2026, 3, 15))

    def test_loan_limit(self):
        for n in range(1, 4):
            self.library.checkout("m1", f"isbn-{n}", DAY)
        with self.assertRaises(LoanError):
            self.library.checkout("m1", "isbn-4", DAY)

    def test_late_return_fee(self):
        loan = self.library.checkout("m1", "isbn-1", DAY)
        self.assertEqual(self.library.return_book(loan.id, date(2026, 3, 18)), Decimal("0.75"))

    def test_early_return_is_free(self):
        loan = self.library.checkout("m1", "isbn-1", DAY)
        self.assertEqual(self.library.return_book(loan.id, date(2026, 3, 10)), Decimal("0.00"))

    def test_double_return(self):
        loan = self.library.checkout("m1", "isbn-1", DAY)
        self.library.return_book(loan.id, DAY)
        with self.assertRaises(LoanError):
            self.library.return_book(loan.id, DAY)

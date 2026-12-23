import unittest
from datetime import date
from decimal import Decimal

from desk import DeskError, Library

DAY = date(2026, 3, 2)


class LoanTests(unittest.TestCase):
    def setUp(self):
        self.library = Library({f"b-{n}": f"Title {n}" for n in range(1, 6)})

    def test_checkout_sets_the_due_date(self):
        self.assertEqual(self.library.checkout("m1", "b-1", DAY).due, date(2026, 3, 16))

    def test_loan_limit(self):
        for n in range(1, 4):
            self.library.checkout("m1", f"b-{n}", DAY)
        with self.assertRaisesRegex(DeskError, "loan limit reached: m1"):
            self.library.checkout("m1", "b-4", DAY)

    def test_a_book_on_loan(self):
        self.library.checkout("m1", "b-1", DAY)
        with self.assertRaisesRegex(DeskError, "book is on loan: b-1"):
            self.library.checkout("m2", "b-1", DAY)

    def test_late_fee(self):
        self.library.checkout("m1", "b-1", DAY)
        self.assertEqual(self.library.return_book(1, date(2026, 3, 19)).fee, Decimal("0.75"))

    def test_a_return_on_the_due_date_is_free(self):
        self.library.checkout("m1", "b-1", DAY)
        self.assertEqual(self.library.return_book(1, date(2026, 3, 16)).fee, 0)

    def test_a_second_return(self):
        self.library.checkout("m1", "b-1", DAY)
        self.library.return_book(1, DAY)
        with self.assertRaisesRegex(DeskError, "loan already returned: 1"):
            self.library.return_book(1, DAY)


if __name__ == "__main__":
    unittest.main()

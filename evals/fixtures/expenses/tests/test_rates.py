import unittest
from decimal import Decimal
from unittest import mock

from expenses import RateError
from expenses.config import Settings
from expenses.rates import Rates
from expenses.retry import retry


class RateTests(unittest.TestCase):
    def rates(self, *replies):
        self.transport = mock.Mock(side_effect=replies)
        return Rates(Settings("https://rates.example.invalid", "token-1"), self.transport)

    def test_retries_a_temporary_error(self):
        self.assertEqual(self.rates((503, {}), (200, {"rate": "0.92"})).rate("USD"), Decimal("0.92"))
        self.assertEqual(self.transport.call_count, 2)

    def test_refused_request_runs_once(self):
        with self.assertRaisesRegex(RateError, "no rate for XXX"):
            self.rates((404, {})).rate("XXX")
        self.assertEqual(self.transport.call_count, 1)


class RetryTests(unittest.TestCase):
    def test_gives_the_last_error_after_three_attempts(self):
        call, sleep = mock.Mock(side_effect=RateError("down", retryable=True)), mock.Mock()
        with self.assertRaisesRegex(RateError, "down"):
            retry(call, sleep=sleep)
        self.assertEqual(call.call_count, 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [0.2, 0.4])

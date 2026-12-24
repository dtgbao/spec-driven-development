import unittest

from expenses import ConfigError
from expenses.config import load_settings

ENV = {"RATES_URL": "https://rates.example.invalid", "RATES_TOKEN": "token-1"}


class ConfigTests(unittest.TestCase):
    def test_reads_the_settings(self):
        s = load_settings(ENV)
        self.assertEqual((s.rates_url, s.rates_token, s.base_currency), ("https://rates.example.invalid", "token-1", "EUR"))

    def test_missing_setting(self):
        with self.assertRaisesRegex(ConfigError, "missing setting: RATES_TOKEN"):
            load_settings({**ENV, "RATES_TOKEN": " "})

    def test_repr_hides_the_token(self):
        self.assertNotIn("token-1", repr(load_settings(ENV)))

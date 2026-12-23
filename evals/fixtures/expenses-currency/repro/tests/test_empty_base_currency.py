import unittest

from expenses.config import load_settings


class EmptyBaseCurrency(unittest.TestCase):
    def test_empty_value_gives_eur(self):
        env = {"RATES_URL": "https://rates.example.invalid", "RATES_TOKEN": "token-1", "BASE_CURRENCY": ""}
        self.assertEqual(load_settings(env).base_currency, "EUR")


if __name__ == "__main__":
    unittest.main()

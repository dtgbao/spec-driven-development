from collections.abc import Callable
from decimal import Decimal

from .config import Settings
from .errors import RateError
from .retry import retry

Transport = Callable[[str, dict[str, str]], tuple[int, dict]]


class Rates:
    """The exchange rates of the rate service. transport(url, headers) returns the status and the JSON body."""

    def __init__(self, settings: Settings, transport: Transport):
        self._settings, self._transport = settings, transport

    def rate(self, currency: str) -> Decimal:
        return retry(lambda: self._fetch(currency))

    def _fetch(self, currency: str) -> Decimal:
        s = self._settings
        try:
            status, body = self._transport(f"{s.rates_url}/{currency}/{s.base_currency}", {"Authorization": f"Bearer {s.rates_token}"})
        except TimeoutError as e:
            raise RateError("rate service timeout", retryable=True) from e
        if status == 429 or status >= 500:
            raise RateError(f"rate service status {status}", retryable=True)
        if status != 200:
            raise RateError(f"no rate for {currency}")
        return Decimal(body["rate"])

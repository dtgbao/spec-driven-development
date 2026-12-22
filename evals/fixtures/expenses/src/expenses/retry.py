import time
from collections.abc import Callable
from typing import TypeVar

from .errors import AppError

T = TypeVar("T")
ATTEMPTS = 3


def retry(call: Callable[[], T], *, attempts: int = ATTEMPTS, delay: float = 0.2,
          sleep: Callable[[float], None] = time.sleep) -> T:
    """Run call again after an AppError with retryable=True. The delay doubles each time.

    The error of the last attempt goes to the caller. Each other error goes to the caller at once.
    """
    for n in range(attempts):
        try:
            return call()
        except AppError as e:
            if not e.retryable or n == attempts - 1:
                raise
            sleep(delay * 2**n)
    raise ValueError("attempts must be 1 or more")

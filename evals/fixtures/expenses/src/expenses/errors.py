"""The errors of the application. The caller shows code and message to the user."""


class AppError(Exception):
    """retryable: the same call can pass later, for example after a timeout."""

    code = "error"

    def __init__(self, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class ConfigError(AppError):
    code = "config"


class ValidationError(AppError):
    code = "validation"


class ReportError(AppError):
    code = "report"


class RateError(AppError):
    code = "rate"

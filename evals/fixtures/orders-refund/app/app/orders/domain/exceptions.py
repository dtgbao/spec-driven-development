from app.shared.exceptions import NotFoundError


class OrderNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Order")


class OrderAlreadyPaidError(Exception): ...


class PaymentDeclinedError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class PaymentUnavailableError(Exception): ...

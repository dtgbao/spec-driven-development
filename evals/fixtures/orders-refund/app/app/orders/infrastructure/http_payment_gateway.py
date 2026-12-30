import os

import httpx

from app.orders.domain.exceptions import PaymentDeclinedError, PaymentUnavailableError


class HttpPaymentGateway:
    def __init__(self, client: httpx.AsyncClient | None = None):
        self.client = client or httpx.AsyncClient(
            base_url=os.environ["PAYMENTS_URL"],
            headers={"Authorization": f"Bearer {os.environ['PAYMENTS_KEY']}"},
            timeout=10,
        )

    async def charge(self, key: str, token: str, cents: int) -> str:
        body = {"token": token, "cents": cents}
        try:
            answer = await self.client.post("/v1/payments", json=body, headers={"Idempotency-Key": key})
        except httpx.TransportError as error:
            raise PaymentUnavailableError() from error
        if answer.status_code == 402:
            raise PaymentDeclinedError(answer.json()["code"])
        if answer.status_code != 201:
            raise PaymentUnavailableError()
        return answer.json()["id"]

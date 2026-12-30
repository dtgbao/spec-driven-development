import asyncio
import json
import selectors
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text

from app import worker
from app.db import Session, engine
from app.main import app
from app.orders.infrastructure.http_payment_gateway import HttpPaymentGateway
from app.orders.presentation.router import get_payments

TABLES = (Path(__file__).parents[1] / "migrations/001_orders.sql").read_text()


def provider(request: httpx.Request) -> httpx.Response:
    token = json.loads(request.content)["token"]
    answers = {"good": (201, {"id": "pay_1"}), "poor": (402, {"code": "card_declined"})}
    status, body = answers.get(token, (500, {}))
    return httpx.Response(status, json=body)


def play(steps):
    """Run the steps on empty tables, with a stand-in for the payment provider."""

    async def main():
        async with engine.begin() as db:
            await db.execute(text("DROP TABLE IF EXISTS orders, jobs"))
            for statement in TABLES.split(";\n"):
                if statement.strip():
                    await db.execute(text(statement))
        gateway = HttpPaymentGateway(httpx.AsyncClient(transport=httpx.MockTransport(provider), base_url="http://pay"))
        app.dependency_overrides[get_payments] = lambda: gateway
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as api:
            await steps(api)
        await engine.dispose()

    asyncio.run(main(), loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()))


async def jobs():
    async with Session() as session:
        return [tuple(r) for r in await session.execute(text("SELECT kind, status, attempts FROM jobs"))]


@pytest.mark.parametrize(("token", "status"), [("good", 200), ("poor", 402), ("down", 503)])
def test_pay(token, status):
    async def steps(api):
        order = (await api.post("/orders", json={"email": "ana@example.com", "cents": 500})).json()
        assert (await api.post(f"/orders/{order['id']}/pay", json={"token": token})).status_code == status
        want = "paid" if status == 200 else "new"
        assert (await api.get(f"/orders/{order['id']}")).json()["status"] == want
        assert await jobs() == ([("send_confirmation", "waiting", 0)] if status == 200 else [])

    play(steps)


def test_the_worker_tries_a_job_again(monkeypatch):
    sent = []

    class Mailer:
        async def send(self, to, subject, body):
            sent.append(to)
            if len(sent) == 1:
                raise OSError("down")

    monkeypatch.setattr(worker, "SmtpMailer", Mailer)

    async def steps(api):
        order = (await api.post("/orders", json={"email": "ana@example.com", "cents": 500})).json()
        await api.post(f"/orders/{order['id']}/pay", json={"token": "good"})
        assert await worker.run_one()
        assert await jobs() == [("send_confirmation", "waiting", 1)]
        assert not await worker.run_one()  # the wait is not over
        async with Session() as session:
            await session.execute(text("UPDATE jobs SET run_at = now()"))
            await session.commit()
        assert await worker.run_one()
        assert await jobs() == [("send_confirmation", "done", 2)]
        assert sent == ["ana@example.com"] * 2

    play(steps)


def test_an_unknown_order():
    async def steps(api):
        assert (await api.get("/orders/9")).status_code == 404

    play(steps)

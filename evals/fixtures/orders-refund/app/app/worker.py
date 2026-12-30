"""Runs the jobs of the table `jobs`, one at a time. A job has 5 attempts."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app import logs
from app.db import Session
from app.orders.application.use_cases.send_confirmation import SendConfirmationUseCase
from app.orders.infrastructure.order_repository import SqlAlchemyOrderRepository
from app.orders.infrastructure.smtp_mailer import SmtpMailer

ATTEMPTS = 5
CLAIM = text("""
    SELECT id, kind, payload, attempts FROM jobs WHERE status = 'waiting' AND run_at <= now()
    ORDER BY run_at LIMIT 1 FOR UPDATE SKIP LOCKED
""")
END = text("""
    UPDATE jobs SET status = :status, attempts = :attempts, run_at = now() + :wait * interval '1 second' WHERE id = :id
""")


async def send_confirmation(session: AsyncSession, payload: dict[str, Any]) -> None:
    await SendConfirmationUseCase(SqlAlchemyOrderRepository(session), SmtpMailer()).execute(payload["order_id"])


HANDLERS: dict[str, Callable[[AsyncSession, dict[str, Any]], Awaitable[None]]] = {
    "send_confirmation": send_confirmation
}


async def run_one() -> bool:
    async with Session() as jobs:
        job = (await jobs.execute(CLAIM)).one_or_none()
        if job is None:
            return False
        attempts, status = job.attempts + 1, "done"
        try:
            async with Session() as session:
                await HANDLERS[job.kind](session, job.payload)
        except Exception:
            status = "waiting" if attempts < ATTEMPTS else "dead"
        await jobs.execute(END, {"id": job.id, "status": status, "attempts": attempts, "wait": 30 * 2**attempts})
        await jobs.commit()
        return True


async def main() -> None:
    logs.setup()
    while True:
        if not await run_one():
            await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())

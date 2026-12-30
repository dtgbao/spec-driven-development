import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

ADD = text("INSERT INTO jobs (kind, payload) VALUES (:kind, CAST(:payload AS jsonb))")


class SqlJobQueue:
    """Adds a job with no commit: `save` of the repository commits both."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, kind: str, payload: dict[str, Any]) -> None:
        await self.session.execute(ADD, {"kind": kind, "payload": json.dumps(payload)})

from typing import Protocol


class UnitOfWork(Protocol):
    """The session of SQLAlchemy fits this port, so it has no adapter."""

    async def commit(self) -> None: ...

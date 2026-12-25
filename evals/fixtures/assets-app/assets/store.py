"""The table of the assets in SQLite. Each change names the status that it starts from, so a late change does nothing."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, fields
from pathlib import Path

from assets.asset import Asset, Kind, Status

MIGRATIONS = sorted((Path(__file__).parent / "migrations").glob("*.sql"))
COLUMNS = ", ".join(f.name for f in fields(Asset))
VALUES = ", ".join(f":{f.name}" for f in fields(Asset))


def migrate(path: Path) -> None:
    """Run each migration that the database does not have. Only assets.setup calls this."""
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    try:
        db.execute("PRAGMA journal_mode=WAL")
        for n in range(_version(db) + 1, len(MIGRATIONS) + 1):
            db.executescript(f"BEGIN; {MIGRATIONS[n - 1].read_text()} PRAGMA user_version = {n}; COMMIT;")
    finally:
        db.close()


def _version(db: sqlite3.Connection) -> int:
    return db.execute("PRAGMA user_version").fetchone()[0]


def _asset(row: sqlite3.Row) -> Asset:
    values = {f.name: row[f.name] for f in fields(Asset)}
    return Asset(**{**values, "kind": Kind(row["kind"]), "status": Status(row["status"])})


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path
        with self._db() as db:
            if _version(db) != len(MIGRATIONS):
                raise RuntimeError("The database is not up to date. Run: python -m assets.setup")

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        """One connection and one transaction. The web process and the worker use the same file."""
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    # For the web process. Each read filters by owner, so the asset of another member is an unknown asset.

    def add(self, asset: Asset) -> Asset:
        """Add the asset, or give the asset that this upload made before."""
        with self._db() as db:
            db.execute(
                f"INSERT INTO assets ({COLUMNS}) VALUES ({VALUES}) ON CONFLICT (owner_id, upload_id) DO NOTHING",
                asdict(asset),
            )
            row = db.execute(
                "SELECT * FROM assets WHERE owner_id = ? AND upload_id = ?", (asset.owner_id, asset.upload_id)
            ).fetchone()
        return _asset(row)

    def find(self, owner_id: str, asset_id: str) -> Asset | None:
        with self._db() as db:
            row = db.execute("SELECT * FROM assets WHERE owner_id = ? AND id = ?", (owner_id, asset_id)).fetchone()
        return _asset(row) if row else None

    def page(self, owner_id: str, before: int | None, limit: int) -> tuple[list[Asset], int | None]:
        """The assets of the owner, the newest first, and the position of the next page."""
        with self._db() as db:
            rows = db.execute(
                "SELECT * FROM assets WHERE owner_id = ? AND seq < ? ORDER BY seq DESC LIMIT ?",
                (owner_id, before or 2**62, limit + 1),
            ).fetchall()
        return [_asset(r) for r in rows[:limit]], rows[limit - 1]["seq"] if len(rows) > limit else None

    # For both processes

    def save(self, asset: Asset, was: Status) -> bool:
        """Save a change. False: the asset is gone or has another status now, and nothing changed."""
        with self._db() as db:
            done = db.execute(
                "UPDATE assets SET status = :status, attempts = :attempts, retry_at = :retry_at, reason = :reason,"
                " claimed = 0 WHERE id = :id AND status = :was",
                {**asdict(asset), "was": was},
            )
        return done.rowcount == 1

    def remove(self, asset: Asset) -> bool:
        """Remove the row. False: the asset is gone or has another status now."""
        with self._db() as db:
            done = db.execute("DELETE FROM assets WHERE id = ? AND status = ?", (asset.id, asset.status))
        return done.rowcount == 1

    # For the worker

    def claim(self, now: int) -> Asset | None:
        """Take the oldest asset that waits. One statement, so two threads never take the same one."""
        with self._db() as db:
            row = db.execute(
                "UPDATE assets SET claimed = 1 WHERE seq = (SELECT seq FROM assets WHERE status = 'processing'"
                " AND claimed = 0 AND retry_at <= ? ORDER BY seq LIMIT 1) RETURNING *",
                (now,),
            ).fetchone()
        return _asset(row) if row else None

    def release_all(self) -> None:
        """A worker that starts takes the work of a worker that stopped."""
        with self._db() as db:
            db.execute("UPDATE assets SET claimed = 0 WHERE claimed = 1")

    def status(self, asset_id: str) -> Status | None:
        with self._db() as db:
            row = db.execute("SELECT status FROM assets WHERE id = ?", (asset_id,)).fetchone()
        return Status(row["status"]) if row else None

    def uploads_before(self, time: int) -> list[Asset]:
        with self._db() as db:
            rows = db.execute("SELECT * FROM assets WHERE status = 'uploading' AND created_at < ?", (time,)).fetchall()
        return [_asset(r) for r in rows]

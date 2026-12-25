"""The table of the assets, on a real SQLite file."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from assets.asset import Asset, Kind, Status
from assets.store import Store, migrate


def new(n: int, owner: str = "ana") -> Asset:
    return Asset(f"id{n}", owner, f"up{n}", f"{n}.png", Kind.IMAGE, 5, 1000 + n)


@pytest.fixture
def store(tmp_path) -> Store:  # these tests need no bucket
    migrate(tmp_path / "assets.db")
    return Store(tmp_path / "assets.db")


def test_a_second_migration_changes_nothing(store):
    store.add(new(1))
    migrate(store.path)
    assert store.find("ana", "id1") == new(1)


def test_a_database_without_the_migrations_is_refused(tmp_path):
    with pytest.raises(RuntimeError, match="assets.setup"):
        Store(tmp_path / "new.db")


def test_the_same_upload_gives_the_same_asset(store):
    store.add(new(1))
    assert store.add(replace(new(2), upload_id="up1")).id == "id1"
    assert store.add(replace(new(3, "ben"), upload_id="up1")).id == "id3"  # the id of another member


def test_the_pages_have_each_asset_one_time(store):
    for n in range(5):
        store.add(new(n))
    store.add(new(9, "ben"))
    first, following = store.page("ana", None, 2)
    store.add(new(6))  # a new asset does not move the next page
    second, following = store.page("ana", following, 2)
    third, end = store.page("ana", following, 2)
    assert [a.id for a in first + second + third] == ["id4", "id3", "id2", "id1", "id0"]
    assert end is None


def test_the_list_uses_the_index(store):
    with sqlite3.connect(store.path) as db:
        plan = db.execute(
            "EXPLAIN QUERY PLAN SELECT * FROM assets WHERE owner_id = 'a' AND seq < 9 ORDER BY seq DESC LIMIT 5"
        ).fetchall()
    assert "assets_of_owner" in plan[0][3] and len(plan) == 1  # no separate sort


def test_a_late_change_does_nothing(store):
    asset = store.add(new(1))
    assert store.save(asset.uploaded(), was=Status.UPLOADING)
    assert not store.save(asset.uploaded(), was=Status.UPLOADING)
    assert not store.remove(asset)  # it is not in the status uploading now
    assert store.status("id1") is Status.PROCESSING


def test_two_threads_never_claim_the_same_asset(store):
    for n in range(20):
        store.save(store.add(new(n)).uploaded(), was=Status.UPLOADING)
    with ThreadPoolExecutor(8) as pool:
        claimed = list(pool.map(lambda _: store.claim(2000), range(25)))
    assert sorted(a.id for a in claimed if a) == sorted(f"id{n}" for n in range(20))


def test_the_database_refuses_a_wrong_status(store):
    store.add(new(1))
    with sqlite3.connect(store.path) as db, pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE assets SET status = 'done'")

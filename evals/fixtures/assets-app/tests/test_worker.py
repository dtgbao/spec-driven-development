"""The worker, with a real database, a real bucket and real files."""

import sqlite3
import threading
import time

import httpx
import pytest

from assets.asset import UPLOAD_TIME
from assets.bucket import BucketDown
from assets.convert import convert
from assets.worker import Worker
from tests.conftest import NOW, wait_for


class Broken:
    """The bucket, but the first PUTS puts fail. With STORED, the file arrives and only the answer is lost."""

    def __init__(self, bucket, puts: int, stored: bool = False) -> None:
        self.bucket, self.puts, self.stored = bucket, puts, stored

    def put(self, *args) -> None:
        self.puts -= 1
        if self.puts < 0 or self.stored:
            self.bucket.put(*args)
        if self.puts >= 0:
            raise BucketDown

    def __getattr__(self, name):
        return getattr(self.bucket, name)


def test_a_damaged_file_fails_after_three_attempts(ana, worker, clock, files, bucket):
    asset_id = ana.upload(files["damaged"])
    for wait in (10, 30):
        assert worker.work_once()
        assert ana.asset(asset_id)["status"] == "processing"
        clock.now += wait - 1
        assert not worker.work_once()  # too early
        clock.now += 1
    assert worker.work_once()
    assert (ana.asset(asset_id)["status"], ana.asset(asset_id)["reason"]) == ("failed", "The file is damaged.")
    assert bucket.keys() == []
    assert ana.delete(asset_id).status_code == 204


@pytest.mark.parametrize("puts, status, kept", [(2, "ready", 1), (3, "failed", 0)])
def test_a_storage_that_does_not_answer_is_an_attempt(ana, store, bucket, clock, files, puts, status, kept):
    asset_id = ana.upload(files["png"])
    worker = Worker(store, Broken(bucket, puts, stored=True), clock)
    while worker.work_once():
        clock.now += 30
    assert ana.asset(asset_id)["status"] == status
    assert len(bucket.keys()) == kept


def test_a_delete_after_a_failed_attempt_leaves_nothing(ana, store, bucket, clock, files):
    asset_id = ana.upload(files["png"])
    Worker(store, Broken(bucket, 1, stored=True), clock).work_once()
    assert ana.delete(asset_id).status_code == 204
    assert bucket.keys() == []


@pytest.mark.parametrize("step", ["convert", "put"])
def test_a_delete_during_the_processing_leaves_nothing(ana, store, bucket, clock, files, step):
    asset_id = ana.upload(files["png"])

    class DeletedInPut(Broken):
        def put(self, *args) -> None:
            assert step == "convert" or ana.delete(asset_id).status_code == 204
            self.bucket.put(*args)

    def deleted_in_convert(*args) -> None:
        convert(*args)
        assert step == "put" or ana.delete(asset_id).status_code == 204

    Worker(store, DeletedInPut(bucket, 0), clock, deleted_in_convert).work_once()
    assert ana.assets() == [] and bucket.keys() == []


def test_a_delete_stops_the_conversion(ana, worker, files, bucket):
    asset_id = ana.upload(files["long"])
    started = threading.Event()

    def watched(*args) -> None:
        started.set()
        convert(*args)

    worker.convert = watched
    thread = threading.Thread(target=worker.work_once)
    thread.start()
    assert started.wait(10)
    time.sleep(0.2)
    assert thread.is_alive()
    ana.delete(asset_id)
    thread.join(1)
    assert not thread.is_alive()
    assert bucket.keys() == []


def test_a_worker_that_stops_leaves_the_work_to_the_next(ana, store, bucket, clock, files):
    asset_id = ana.upload(files["png"])
    first = Worker(store, bucket, clock)
    first.stop.set()
    first.work_once()
    assert (ana.asset(asset_id)["status"], store.find("ana", asset_id).attempts) == ("processing", 0)
    store.release_all()
    assert Worker(store, bucket, clock).work_once()
    assert ana.asset(asset_id)["status"] == "ready"


def test_the_oldest_asset_is_first(ana, ben, worker, files):
    first, second = ana.upload(files["png"]), ben.upload(files["png"])
    worker.work_once()
    assert (ana.asset(first)["status"], ben.asset(second)["status"]) == ("ready", "processing")


def test_an_upload_that_is_not_complete_is_removed_after_24_hours(ana, worker, clock, files, bucket):
    started = ana.start(files["png"]).json()
    httpx.put(started["upload_url"], content=files["png"].read_bytes())
    clock.now = NOW + UPLOAD_TIME
    worker.clean()
    assert bucket.keys() == [f"incoming/{started['asset']['id']}"]
    clock.now += 1
    worker.clean()
    assert bucket.keys() == []
    assert worker.store.status(started["asset"]["id"]) is None


def test_the_cleanup_keeps_the_files_of_the_other_assets(ana, worker, clock, files, bucket):
    ana.upload(files["png"])
    worker.work_once()
    ana.upload(files["png"])
    before = bucket.keys()
    clock.now += 10 * UPLOAD_TIME
    worker.clean()
    assert bucket.keys() == before and len(before) == 2


def test_an_unexpected_error_is_an_attempt(ana, store, bucket, clock, files):
    asset_id = ana.upload(files["png"])

    def broken(*args) -> None:
        raise ZeroDivisionError

    worker = Worker(store, bucket, clock, broken)
    while worker.work_once():
        clock.now += 30
    assert (ana.asset(asset_id)["status"], ana.asset(asset_id)["reason"]) == ("failed", "The processing failed.")
    assert bucket.keys() == []


def test_a_database_error_does_not_stop_the_worker(ana, store, bucket, clock, files, monkeypatch):
    asset_id = ana.upload(files["png"])
    claim, errors = store.claim, [sqlite3.OperationalError("database is locked")] * 3

    def locked(now: int):
        if errors:
            raise errors.pop()
        return claim(now)

    monkeypatch.setattr(store, "claim", locked)
    worker = Worker(store, bucket, clock)
    thread = threading.Thread(target=worker.run)
    thread.start()
    try:
        wait_for(lambda: ana.asset(asset_id)["status"] == "ready")
    finally:
        worker.stop.set()
        thread.join(10)
    assert not errors

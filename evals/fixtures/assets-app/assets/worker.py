"""The worker process: python -m assets.worker. It processes two files at a time and cleans the temporary area."""

import fcntl
import logging
import os
import signal
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path

from assets.asset import TEMPORARY, UPLOAD_TIME, Asset, Status
from assets.bucket import Bucket, BucketDown, MissingFile
from assets.config import Settings
from assets.convert import Damaged, Stopped, convert
from assets.store import Store

THREADS = 2
WAIT = 0.5  # seconds between two looks at an empty queue
CLEAN_EACH = 60  # seconds
log = logging.getLogger("assets.worker")


class Worker:
    def __init__(self, store: Store, bucket: Bucket, clock: Callable[[], float] = time.time, convert=convert) -> None:
        self.store = store
        self.bucket = bucket
        self.clock = clock
        self.convert = convert
        self.stop = threading.Event()

    def run(self) -> None:
        self.store.release_all()
        threads = [threading.Thread(target=self._loop, args=(self.work_once, WAIT)) for _ in range(THREADS)]
        threads.append(threading.Thread(target=self._loop, args=(self.clean, CLEAN_EACH)))
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    def _loop(self, work: Callable[[], bool], wait: float) -> None:
        while not self.stop.is_set():
            try:
                again = work()
            except Exception:  # a database or a bucket that is away for a moment must not stop the worker
                log.exception("The work failed")
                again = False
            if not again:
                self.stop.wait(wait)

    def work_once(self) -> bool:
        """Process the oldest asset that waits. False: nothing waits."""
        asset = self.store.claim(int(self.clock()))
        if asset:
            self.process(asset)
        return asset is not None

    def process(self, asset: Asset) -> None:
        try:
            with tempfile.TemporaryDirectory() as folder:
                original, copy = Path(folder, "original"), Path(folder, "copy" + Path(asset.copy_key).suffix)
                self.bucket.download(asset.original_key, original)
                self.convert(asset.kind, original, copy, lambda: self.stop.is_set() or self._deleted(asset))
                self.bucket.put(asset.copy_key, copy, asset.content_type)
        except Stopped:
            return  # deleted: clean() removes the original. Or the worker stops: the next worker starts again
        except (Damaged, MissingFile):
            return self._failed(asset, "The file is damaged.")
        except BucketDown:
            return self._failed(asset, "The storage did not answer.")
        except Exception:  # a fault of this app: the asset must not stay in process without an end
            log.exception("The processing of %s failed", asset.id)
            return self._failed(asset, "The processing failed.")
        if self.store.save(asset.processed(), was=asset.status):
            self._delete(asset.original_key)
        else:  # the owner deleted the asset during the processing
            self._delete(asset.copy_key, asset.original_key)

    def _deleted(self, asset: Asset) -> bool:
        return self.store.status(asset.id) is None

    def _failed(self, asset: Asset, reason: str) -> None:
        after = asset.attempt_failed(reason, int(self.clock()))
        saved = self.store.save(after, was=asset.status)
        if not saved or after.status is Status.FAILED:
            self._delete(asset.copy_key, asset.original_key)

    def _delete(self, *keys: str) -> None:
        """Delete the files, and wait for the bucket if it does not answer."""
        for seconds in (1, 5, 30, 60, 0):
            try:
                return self.bucket.delete(*keys)
            except BucketDown:
                if self.stop.wait(seconds):
                    break
        log.error("Not deleted: %s", ", ".join(keys))

    def clean(self) -> bool:
        """Remove each upload that is not complete after 24 hours, and each original that no asset needs."""
        for asset in self.store.uploads_before(int(self.clock()) - UPLOAD_TIME):
            self.store.remove(asset)
        for key in self.bucket.keys(TEMPORARY):
            if self.store.status(key.removeprefix(TEMPORARY)) not in (Status.UPLOADING, Status.PROCESSING):
                self.bucket.delete(key)
        return False


def main() -> None:
    logging.basicConfig(format="%(name)s: %(message)s")
    settings = Settings.from_env(os.environ)
    worker = Worker(Store(settings.database), Bucket(settings))
    with (settings.data / "worker.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            sys.exit("Another worker runs.")
        for s in (signal.SIGINT, signal.SIGTERM):
            signal.signal(s, lambda *_: worker.stop.set())
        worker.run()


if __name__ == "__main__":
    main()

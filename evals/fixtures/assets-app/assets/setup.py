"""Prepare the database and the bucket: python -m assets.setup. A second run changes nothing."""

import os
import sys
import time

from assets.bucket import Bucket, BucketDown
from assets.config import Settings
from assets.store import migrate


def main() -> None:
    settings = Settings.from_env(os.environ)
    migrate(settings.database)
    for _ in range(60):  # a new container needs some seconds
        try:
            return Bucket(settings).set_up(settings.origin)
        except BucketDown as e:
            error = e
            time.sleep(1)
    sys.exit(f"The bucket does not answer: {error}")


if __name__ == "__main__":
    main()

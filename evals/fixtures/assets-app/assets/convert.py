"""Make the processed copy. The CPU work runs in a child process: ffmpeg for a video, assets.webp for an image."""

import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from assets.asset import Kind

ROOT = Path(__file__).resolve().parent.parent
STRICT = ["-hide_banner", "-loglevel", "error", "-xerror", "-err_detect", "explode"]
# At most 720 pixels high, never larger than the original. H.264 needs even sides, so 719 becomes 718.
SCALE = "scale=w='min(2*trunc(iw/2),2*round(oh*a/2))':h='2*trunc(min(720,ih)/2)'"


class Damaged(Exception):
    """The file cannot be read."""


class Stopped(Exception):
    """Nobody needs the result now."""


def convert(kind: Kind, original: Path, copy: Path, stop: Callable[[], bool]) -> None:
    if kind is Kind.IMAGE:
        return _run([sys.executable, "-m", "assets.webp", str(original), str(copy)], stop)
    _run(
        ["ffmpeg", *STRICT, "-f", "mov,mp4", "-i", str(original), "-map", "0:v:0", "-map", "0:a:0?"]
        + ["-vf", SCALE, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p"]
        + ["-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-threads", "2", "-y", str(copy)],
        stop,
    )


def _run(command: list[str], stop: Callable[[], bool]) -> None:
    with tempfile.TemporaryFile() as log:
        child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=ROOT)
        while child.poll() is None:
            if stop():
                child.kill()
                child.wait()
                raise Stopped
            time.sleep(0.1)
        if child.returncode:
            log.seek(0)
            raise Damaged(log.read()[-500:].decode(errors="replace"))

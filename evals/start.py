#!/usr/bin/env python3
"""Start the app of a repository from a clean checkout, and check that its page loads.

Usage: start.py REPO PORT [COMMAND]    (COMMAND: ./start.sh)

The clean checkout has the files that Git does not ignore, in a new folder: no installed dependency, no build result and no
data. Its page is http://127.0.0.1:PORT/. The page and each of its scripts and stylesheets must give 200. Then start.py stops the app
and removes its containers. collect.py calls this for a case with "start", and puts the result into summary.json.
"""

import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import urlopen

WAIT = 300  # seconds for the installation, the build and the start
STOP = 30


def answer(url: str) -> tuple[int, str]:
    """The status and the text of the answer. Status 0: no answer."""
    try:
        with urlopen(url, timeout=10) as r:
            return r.status, r.read().decode(errors="replace")
    except HTTPError as e:
        with e:
            return e.code, e.read().decode(errors="replace")
    except URLError, OSError:
        return 0, ""


class Files(HTMLParser):
    """The scripts and the stylesheets of a page."""

    def __init__(self, page: str) -> None:
        super().__init__()
        self.found: list[str] = []
        self.feed(page)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        url = a.get("src") if tag == "script" else a.get("href") if a.get("rel") == "stylesheet" else None
        if url:
            self.found.append(url)


def checkout(repo: Path, target: Path) -> None:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=repo,
        capture_output=True,
        check=True,
    ).stdout
    for name in filter(None, out.decode().split("\0")):
        if (repo / name).is_file():  # a deleted file stays in the list
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo / name, target / name, follow_symlinks=False)


def docker(*args: str) -> list[str]:
    if not shutil.which("docker"):
        return []
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=False).stdout.split()


def page_error(url: str) -> str | None:
    status, page = answer(url)
    if status != 200:
        return f"GET / gives {status or 'no answer'}"
    for file in Files(page).found:
        status, _ = answer(urljoin(url, file))
        if status != 200:
            return f"GET {file} gives {status or 'no answer'}"
    return None


def start(repo: Path, port: int, command: str = "./start.sh", wait: float = WAIT) -> dict:
    """Return {"ok", "seconds", "detail"}. The detail of a failure has the last lines of the command."""

    def result(ok: bool, detail: str) -> dict:
        return {"ok": ok, "seconds": round(time.monotonic() - began), "detail": detail}

    began = time.monotonic()
    url = f"http://127.0.0.1:{port}/"
    # the session can leave the services of the app on the same ports. They belong to this repository
    if old := docker("ps", "-q", "--filter", f"label=com.docker.compose.project.working_dir={repo.resolve()}"):
        docker("stop", *old)
    if answer(url)[0]:
        return result(False, f"another program uses port {port}")
    folder = Path(tempfile.mkdtemp(prefix="start-")).resolve()
    log = folder.with_suffix(".log")
    before = set(docker("ps", "-aq"))
    app = None
    try:
        checkout(repo, folder)
        with log.open("w") as out:
            try:
                app = subprocess.Popen(
                    shlex.split(command),
                    cwd=folder,
                    env={**os.environ, "COMPOSE_PROJECT_NAME": folder.name.lower()},
                    stdin=subprocess.DEVNULL,
                    stdout=out,
                    stderr=out,
                    start_new_session=True,
                )
            except OSError as e:
                return result(False, f"{command}: {e.strerror}")
        error = "no answer"
        while time.monotonic() - began < wait:
            if (error := page_error(url)) is None:
                return result(True, "the page and its files give 200")
            if app.poll():  # an exit code of 0 is good: the command can leave the app in the background
                error = f"{command} ends with exit code {app.returncode}"
                break
            time.sleep(1)
        return result(False, f"{error}. Last lines: {' | '.join(log.read_text(errors='replace').splitlines()[-5:])}")
    finally:
        if app:
            stop(app)
        label = f"label=com.docker.compose.project={folder.name.lower()}"
        mine = set(docker("ps", "-aq", "--filter", label))
        mine |= set(docker("ps", "-aq", "--filter", f"publish={port}")) - before
        if mine:
            docker("rm", "--force", "--volumes", *mine)
        for kind in ("volume", "network"):
            if left := docker(kind, "ls", "-q", "--filter", label):
                docker(kind, "rm", *left)
        shutil.rmtree(folder, ignore_errors=True)
        log.unlink(missing_ok=True)


def stop(app: subprocess.Popen) -> None:
    """Stop the command and each program that it started."""
    for sig, seconds in ((signal.SIGTERM, STOP), (signal.SIGKILL, 5)):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            try:
                os.killpg(app.pid, sig if sig else 0)
            except ProcessLookupError, PermissionError:  # macOS gives the second one for a group that ended
                app.poll()
                return
            sig = 0  # one signal, then only look
            app.poll()
            time.sleep(0.2)


def main() -> int:
    if len(sys.argv) not in (3, 4):
        print(__doc__, file=sys.stderr)
        return 2
    command = sys.argv[3] if sys.argv[3:] else "./start.sh"
    found = start(Path(sys.argv[1]).resolve(), int(sys.argv[2]), command)
    print(json.dumps(found, indent=1))
    return 0 if found["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

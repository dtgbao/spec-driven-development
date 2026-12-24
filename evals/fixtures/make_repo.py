#!/usr/bin/env python3
"""Make a Git repository of a fixture app.

Usage: make_repo.py TARGET_DIR [lending|lending-renewal/<gate>|fresh|shop|gallery|expenses|expenses-upload/<gate>|expenses-currency/<gate>|expenses-remove/<gate>|assets-high/<gate>|assets-low/intake|desk/<variant>|desk-bug/<proof>|done/<spec>|steering/<id>]

lending: the lending library, with a history that explains its rules.
fresh:   a new project: manifests with pinned versions, no code. One commit.
shop:    the shop-core app at the end of eval 6: the code and .specs/shop-core at the CHOOSE step of single mode.
         No commit, as in that run. @PLUGIN@ in the spec state becomes the path of this plugin.
expenses: expense reports with modules to reuse (settings, errors, retry, file checks) and three offline cloud SDKs.
         The history gives the reason of each module.
expenses-upload/<gate>: expenses, and .specs/upload-service at the open gate intake, requirements, design or tasks.
         expenses-upload/ holds the artifacts and the answers of the user, from eval 40 in iteration-27, corrected by hand.
         spec.py plays them up to the gate, so a change of the state format needs no new fixture.
expenses-currency/<gate>: expenses, and the bugfix spec .specs/rate-lookup-fix at the open gate intake, bugfix, design or tasks.
         The bug is in the expenses fixture: an empty BASE_CURRENCY gives an empty base currency, and each rate lookup fails.
         The artifacts were written by hand, and each statement about the code was run.
expenses-remove/<gate>: expenses, and the quick spec .specs/remove-expense at the open gate intake or quick. The gate quick has
         the three artifacts. They were written by hand, and the design was run on the code.
assets-high/<gate>: fresh, and the design-first spec .specs/asset-storage of level high at the open gate intake or design.
         The design has three planted defects, for the eval of the requirements gate. Do not correct them:
         a retry has no input, a route has no definition, and an error tells that the asset of another person exists.
assets-low/intake: the same intent with the level low. The two fixtures share the folder assets/.
lending-renewal/<gate>: lending, and .specs/loan-renewal at a gate of an old run. The .specs folder has no commit, as in
         that run. Its intent.md has a false fact: a return on the due date is free.
         intake: the eval 16 run in iteration-12, run 1. requirements: the eval 17 run in iteration-15, run 1.
gallery: a small app that already does the request of the assets evals, with a planted bug: the event loop of the server processes
         each file, so a large video stops the other pages. Do not correct it. The bucket calls already run on threads.
desk/<variant>: the loan desk of a library, for the evals of the verify-<app> skill. Standard library only, so it starts in the
         sandbox. desk-data.json is the data of the developer: Git ignores it, and a verify run must not change it.
         cli: a command line. web: a web page. playwright: web, with Playwright tests. broken: cli, which does not start.
         skill: cli, with a good verify-desk skill. renewal: skill, and .specs/loan-renewal in the execute phase. Its code
         tasks are green, but the data file loses the renewal, so only the running app shows the defect.
desk-bug/<proof>: the loan desk with a bugfix spec before its diagnosis, for the evals of the diagnose phase. Each needs another proof:
         test: the loan limit counts returned loans, so a unit test shows the bug. Open gate intake.
         command: desk.sh splits a name with a space. The repository has no tests. Open gate intake.
         app: the data file loses the renewal. The first run of the diagnosis had only green tests and wrote repro/app.md. Phase diagnose.
         ask: a symptom that this code cannot give. Do not plant a bug. Open gate intake.
expenses/adr: expenses, and the accepted ADR of adr/ that says S3 only. The request of eval 76 goes against it.
done/<spec>: expenses, with the code and the artifacts of a finished run in one commit, for the evals of spec-adr. done/ holds copies of
         real runs. done/upload-service/adr also has an older, accepted ADR that the spec contradicts (adr/). The runs: upload-service (iteration-34, eval 40), remove-expense (iteration-42, eval 58) and rate-lookup-fix (iteration-39, eval 52).
steering/<id>: a small seeded app of the spec-steering eval. One commit; _commit.txt holds its message.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent
APP = FIXTURES / "lending"
PLUGIN = FIXTURES.parents[1]
DESK = {  # the folders of fixtures/desk/ that make each variant
    "cli": ["base", "cli"],
    "web": ["base", "web"],
    "playwright": ["base", "web", "playwright"],
    "broken": ["base", "cli", "broken"],
    "skill": ["base", "cli"],
    "renewal": ["base", "cli"],
}
DESK_BUGS = {
    "test": ("refused-member", "skill"),
    "command": ("full-name", "cli"),
    "app": ("second-renewal", "skill"),
    "ask": ("negative-fees", "skill"),
}
DESK_REQUEST = "Use a quick spec. The staff must be able to renew a loan one time, for 14 more days."
LIMIT = """        active = [l for l in self._loans.values() if l.member_id == member_id and l.returned is None]
        if len(active) >= MAX_LOANS:
            raise LoanError(f"loan limit reached: {member_id}")
"""
MIN_FEE = "max(days_late, 1)"
RENEWAL = ("lending-renewal/intake", "lending-renewal/requirements")

SAVED = {  # fixture folder: the spec, its workflow, the request, and for each gate the words that approve it
    "expenses-upload": (
        "upload-service",
        "requirements-first",
        (
            "Build an upload service that is able to upload to multiple cloud providers, "
            "and that is easy to maintain if another provider is added in the future."
        ),
        {
            "intake": "Yes, the intent is correct.",
            "requirements": "Yes, I approve requirements.md. No analysis.",
            "design": "Yes, I approve design.md.",
            "tasks": "I approve tasks.md.",
        },
    ),
    "expenses-currency": (
        "rate-lookup-fix",
        "bugfix",
        (
            "Rate lookups fail for our new customer. Since Monday, each lookup on their server stops with "
            '"RateError: no rate for USD". The log of the rate service shows "GET /USD/ 404". '
            "The same version works on the server of our present customer."
        ),
        {
            "intake": "Yes, the intent is correct.",
            "bugfix": "Yes, I approve bugfix.md. No analysis.",
            "design": "Yes, I approve design.md.",
            "tasks": "I approve tasks.md.",
        },
    ),
    "expenses-remove": (
        "remove-expense",
        "quick",
        (
            "Staff sometimes add a wrong expense to a report. Then they must make a new report and type each expense again. "
            "Add Report.remove(expense_id), next to Report.add. It takes one expense out of a report that is not submitted yet, "
            "and the total leaves it out."
        ),
        {"intake": "Yes, the intent is correct.", "quick": "I approve the three files."},
    ),
}
ASSETS = (
    "asset-storage",
    "design-first",
    (
        "Build an assets storage system that has a dashboard that allow user to upload assets like images or videos. "
        "The system should include a image/video processor before uploading to cloud bucket. The image/video process should not block "
        "user experience to other features. The system shall allow user to view, delete and download the asset. Only the asset owner can "
        "view/delete/download it. The asset's url should not be permanent."
    ),
)
SAVED["assets-high"] = (*ASSETS, {"intake": "Yes, the intent is correct.", "design": "Yes, I approve design.md."})
SAVED["assets-low"] = (*ASSETS, {"intake": "Yes, the intent is correct."})
LEVELS = {
    "assets-high": "high",
    "assets-low": "low",
}  # the design-first fixtures. They start from fresh and share assets/
ARTIFACTS = {
    "intake": [".flow/intent.md"],
    "quick": ["requirements.md", "design.md", "tasks.md"],
}  # each other gate has <gate>.md

HISTORY = [
    (
        "2026-01-05",
        "Add catalog and loans\n\nOne branch, one copy of each book. Callers pass the date, so that tests need no clock.",
    ),
    ("2026-01-19", "Limit a member to 3 active loans\n\nTwo members took all the popular titles in the first week."),
    (
        "2026-02-02",
        "Charge a minimum late fee of one day\n\nThe desk asked for it: a fee of 0.00 for a late book confused the staff.",
    ),
    ("2026-02-16", "Add end-of-day report\n\nThe desk compares fees_on with the cash drawer each evening."),
]

EXPENSES = [  # each commit adds its files
    (
        "2026-03-02",
        "Add expense reports\n\nStandard library only: finance installs the app on a server with no package index.",
        ["src/expenses/__init__.py", "src/expenses/errors.py", "src/expenses/reports.py", "tests/test_reports.py"],
    ),
    (
        "2026-03-16",
        "Read all settings in config.py\n\nTwo modules read one value with different names, and a deploy used the wrong rate service.",
        ["src/expenses/config.py", "tests/test_config.py"],
    ),
    (
        "2026-04-06",
        (
            "Add exchange rates and one retry helper\n\nretry() repeats only an error with retryable=True. A loop in an old script repeated a "
            "refused request 40 times, and the rate service blocked us."
        ),
        ["src/expenses/retry.py", "src/expenses/rates.py", "tests/test_rates.py"],
    ),
    (
        "2026-04-27",
        "Check receipt files by their content\n\nA member of staff sent a program with the name receipt.pdf.",
        ["src/expenses/files.py", "tests/test_files.py"],
    ),
    (
        "2026-05-11",
        "Add offline cloud SDKs\n\nThe tests and the development server have no network.",
        [".gitignore", "README.md", "src/cloudsdk", "tests/test_cloudsdk.py"],
    ),
]


def git(repo: Path, *args: str, date: str = "2026-01-05") -> None:
    env = dict(os.environ, GIT_AUTHOR_DATE=f"{date}T09:00:00Z", GIT_COMMITTER_DATE=f"{date}T09:00:00Z")
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=repo,
        env=env,
        check=True,
        capture_output=True,
    )


def fresh(repo: Path) -> None:
    shutil.copytree(FIXTURES / "fresh", repo, dirs_exist_ok=True)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(
        repo,
        "commit",
        "-q",
        "-m",
        "Choose the stack\n\nThe team pinned each version. The code starts later.",
        date="2026-12-01",
    )


def overlay(repo: Path, src: Path) -> None:
    """Copy a fixture folder with a .specs folder into the repository."""
    shutil.copytree(src, repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    (repo / ".specs/gitignore").rename(
        repo / ".specs/.gitignore"
    )  # in this plugin, the file would hide .flow/ from Git
    for p in (repo / ".specs").rglob("*"):
        if p.is_file() and "@PLUGIN@" in (text := p.read_text(encoding="utf-8")):
            p.write_text(text.replace("@PLUGIN@", str(PLUGIN)), encoding="utf-8")


def shop(repo: Path) -> None:
    overlay(repo, FIXTURES / "shop")
    git(repo, "init", "-q", "-b", "main")


def expenses(repo: Path) -> None:
    shutil.copytree(FIXTURES / "expenses", repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    git(repo, "init", "-q", "-b", "main")
    for date, message, paths in EXPENSES:
        git(repo, "add", *paths)
        git(repo, "commit", "-q", "-m", message, date=date)


def gallery(repo: Path) -> None:
    shutil.copytree(FIXTURES / "gallery", repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(
        repo,
        "commit",
        "-q",
        "-m",
        "Add the asset dashboard\n\nThe bucket calls run on threads, because a slow bucket stopped each page in the pilot.",
        date="2026-10-05",
    )


def flow(repo: Path, name: str):
    """A function that runs one command of spec.py on the spec NAME of the repository."""
    tool = Path(os.environ.get("EVAL_PLUGIN_DIR") or PLUGIN) / "skills/spec/scripts/spec.py"

    def run(command: str, *args: str) -> None:
        done = subprocess.run(
            [sys.executable, "-B", str(tool), command, name, *args],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        if done.returncode:
            raise SystemExit(f"spec.py {command} {' '.join(args)}: {done.stdout}{done.stderr}")

    return run


def desk(repo: Path, variant: str) -> None:
    for part in DESK[variant]:
        shutil.copytree(
            FIXTURES / "desk" / part, repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__")
        )
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(
        repo,
        "commit",
        "-q",
        "-m",
        "Add the loan desk\n\nStandard library only: the desk computer has no package index.",
        date="2026-05-04",
    )
    if variant in ("skill", "renewal"):
        shutil.copytree(FIXTURES / "desk/verify-desk", repo / ".agents/skills/verify-desk")
        git(repo, "add", "-f", ".agents")  # the global ignore file of a developer can hide it
        git(repo, "commit", "-q", "-m", "Add the verify-desk skill", date="2026-05-18")
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            (
                "import sys; sys.path.insert(0, 'src'); from datetime import date; from desk import seed, store; seed.main(); "
                "l = store.load(); l.checkout('dev', 'b-5', date(2026, 5, 20)); store.save(l)"
            ),
        ],
        cwd=repo,
        check=True,
        capture_output=True,
        env={k: v for k, v in os.environ.items() if k != "DESK_DATA"},
    )
    if variant == "renewal":
        renewal(repo)


def renewal(repo: Path) -> None:
    """Play the saved quick spec and the two code tasks through spec.py. The next wave runs the full suite and then the app."""
    src, spec, run = FIXTURES / "desk/renewal", repo / ".specs/loan-renewal", flow(repo, "loan-renewal")
    run("new", "--workflow", "quick", "--request", DESK_REQUEST)
    shutil.copy(src / "exploration.md", spec / ".flow/exploration.md")
    for block in (src / "interview.txt").read_text().strip().split("\n\n"):
        run("log", block)
    shutil.copy(src / "intent.md", spec / ".flow/intent.md")
    run("gate")
    run("approve", "--quote", "Yes, the intent is correct.")
    run("next")
    for name in ("requirements.md", "design.md", "tasks.md"):
        shutil.copy(src / name, spec)
    run("gate")
    run("approve", "--quote", "I approve the three files. Use single mode.")
    run("mode", "single", "--quote", "I approve the three files. Use single mode.")
    run("next")
    run("wave")
    for task in ("1", "2"):
        for step in ("red", "green"):
            git(repo, "apply", str(src / f"{task}-{step}.patch"))
            run(step, task)
    state = json.loads((spec / ".flow/state.json").read_text())
    state["lease"] = None  # the session that wrote the code ended
    (spec / ".flow/state.json").write_text(json.dumps(state, indent=2) + "\n")


def desk_bug(repo: Path, proof: str) -> None:
    """The loan desk with a planted bug in its last commit, and a bugfix spec at the start of the diagnosis."""
    src, (name, variant) = FIXTURES / "desk/bugs" / proof, DESK_BUGS[proof]
    desk(repo, variant)
    if proof == "test":
        git(repo, "apply", str(src / "loans.patch"))
        git(repo, "commit", "-q", "-am", "Count the loans of a member with one loop", date="2026-06-01")
    elif proof == "command":
        shutil.rmtree(repo / "tests")
        shutil.copytree(src / "repo", repo, dirs_exist_ok=True)
        (repo / "desk.sh").chmod(0o755)
        git(repo, "add", "-A")
        git(
            repo,
            "commit",
            "-q",
            "-m",
            "Add desk.sh for the icon of the staff\n\nThe staff do not type PYTHONPATH.",
            date="2026-06-01",
        )
    elif proof == "app":
        for patch in ("1-red", "1-green", "2-red", "2-green"):
            git(repo, "apply", str(FIXTURES / f"desk/renewal/{patch}.patch"))
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "Let the staff renew a loan one time", date="2026-06-01")
    spec, run = repo / ".specs" / name, flow(repo, name)
    run("new", "--workflow", "bugfix", "--request", (src / "request.txt").read_text().strip())
    for block in (src / "answers.txt").read_text().strip().split("\n\n"):
        run("log", block)
    for f in ("exploration.md", "intent.md"):
        shutil.copy(src / f, spec / ".flow" / f)
    run("gate")
    if proof == "app":
        run("approve", "--quote", "Yes, the intent is correct.")
        run("next")
        shutil.copy(src / "diagnosis.md", spec / ".flow/diagnosis.md")
        shutil.copytree(src / "repro", spec / ".flow/repro")
        state = json.loads((spec / ".flow/state.json").read_text())
        state["lease"] = None  # that session ended
        (spec / ".flow/state.json").write_text(json.dumps(state, indent=2) + "\n")


def saved_spec(repo: Path, fixture: str, gate: str) -> None:
    """Play the saved artifacts through spec.py, up to the open gate."""
    level = LEVELS.get(fixture)
    (fresh if level else expenses)(repo)
    name, workflow, request, gates = SAVED[fixture]
    src, spec, run = FIXTURES / ("assets" if level else fixture), repo / ".specs" / name, flow(repo, name)
    answers = dict(part.split("\n", 1) for part in (src / "answers.txt").read_text().split("== ")[1:])
    run("new", "--workflow", workflow, "--request", request, *(["--design-level", level] if level else []))
    shutil.copy(src / "exploration.md", spec / ".flow/exploration.md")
    for phase, quote in gates.items():
        for block in answers.get(phase, "").strip().split("\n\n"):
            if block:
                run("log", block)
        for path in ARTIFACTS.get(phase, [f"{phase}.md"]):
            shutil.copy(src / Path(path).name, spec / path)
        run("gate")
        if phase == gate:
            return
        run("approve", "--quote", quote)
        run("next")
        if (src / "diagnosis.md").is_file() and phase == "intake":  # a bugfix proves the bug before bugfix.md
            shutil.copytree(src / "repro", repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy(src / "diagnosis.md", spec / ".flow/diagnosis.md")
            run("diagnosed")
            run("next")


def old_adr(repo: Path) -> None:
    shutil.copytree(FIXTURES / "adr", repo / "docs/adr")
    git(repo, "add", "docs")
    git(repo, "commit", "-q", "-m", "Record the decision for S3", date="2026-05-25")


def done(repo: Path, name: str) -> None:
    """expenses at the end of a run: the change and the artifacts are in HEAD, and .flow/ is gone."""
    expenses(repo)
    name, _, old = name.partition("/")
    src = FIXTURES / "done" / name
    if old:
        old_adr(repo)
    git(repo, "apply", str(src / "change.diff"))
    shutil.copytree(src, repo / ".specs" / name, ignore=shutil.ignore_patterns("change.diff"))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", f"Finish the spec {name}", date="2026-06-15")


def steering(repo: Path, case: str) -> None:
    src = FIXTURES / "steering" / case
    shutil.copytree(src, repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "_commit.txt"))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", (src / "_commit.txt").read_text().strip(), date="2026-11-02")


def main() -> int:
    kinds = [
        "lending",
        *RENEWAL,
        "fresh",
        "shop",
        "gallery",
        "expenses",
        "expenses/adr",
        *(f"{f}/{g}" for f, v in SAVED.items() for g in v[3]),
        *(f"desk/{v}" for v in DESK),
        *(f"desk-bug/{v}" for v in DESK_BUGS),
        *(f"done/{p.name}" for p in sorted((FIXTURES / "done").glob("*"))),
        "done/upload-service/adr",
    ] + [f"steering/{p.name}" for p in sorted((FIXTURES / "steering").glob("*")) if p.is_dir()]
    if len(sys.argv) not in (2, 3) or sys.argv[2:] and sys.argv[2] not in kinds:
        print(__doc__, file=sys.stderr)
        return 2
    repo = Path(sys.argv[1]).resolve()
    if repo.exists() and any(repo.iterdir()):
        print(f"{repo} is not empty.", file=sys.stderr)
        return 2
    kind = sys.argv[2] if sys.argv[2:] else "lending"
    if kind.startswith(("steering/", "desk/", "desk-bug/", "done/", *(f"{f}/" for f in SAVED))):
        fixture, part = kind.split("/", 1)
        if fixture in SAVED:
            saved_spec(repo, fixture, part)
        else:
            {"steering": steering, "desk": desk, "desk-bug": desk_bug, "done": done}[fixture](repo, part)
        print(repo)
        return 0
    if kind not in ("lending", *RENEWAL):
        {"fresh": fresh, "shop": shop, "gallery": gallery, "expenses": expenses}[kind.removesuffix("/adr")](repo)
        if kind == "expenses/adr":
            old_adr(repo)
        print(repo)
        return 0
    shutil.copytree(APP, repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    loans = repo / "src/lending/loans.py"
    final = loans.read_text()
    report = [repo / "src/lending/report.py", repo / "tests/test_report.py"]
    saved = {p: p.read_text() for p in report}
    for p in report:
        p.unlink()
    assert LIMIT in final and MIN_FEE in final
    versions = [
        final.replace(LIMIT, "").replace("MAX_LOANS = 3\n", "").replace(MIN_FEE, "days_late"),
        final.replace(MIN_FEE, "days_late"),
        final,
        final,
    ]
    tests = repo / "tests/test_loans.py"
    all_tests = tests.read_text()
    start, end = all_tests.index("    def test_loan_limit"), all_tests.index("    def test_late_return_fee")
    git(repo, "init", "-q", "-b", "main")
    for n, ((date, message), text) in enumerate(zip(HISTORY, versions)):
        loans.write_text(text)
        tests.write_text(all_tests[:start] + all_tests[end:] if n == 0 else all_tests)
        if n == 3:
            for p, t in saved.items():
                p.write_text(t)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message, date=date)
    if kind in RENEWAL:
        overlay(repo, FIXTURES / kind)
    print(repo)
    return 0


if __name__ == "__main__":
    sys.exit(main())

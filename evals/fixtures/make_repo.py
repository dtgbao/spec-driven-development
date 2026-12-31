#!/usr/bin/env python3
"""Make a Git repository of a fixture app.

Usage: make_repo.py TARGET_DIR [lending|fresh|shop|expenses|assets-app|parcels|expenses-upload/<gate>|asset-storage/<gate>|invoices-go/<gate>|orders-refund/<gate>|desk/<variant>|done/<spec>|steering/<id>]

lending: the lending library, with a history that explains its rules.
fresh:   a new project: manifests with pinned versions, no code. One commit.
shop:    the shop-core app at the end of the old eval 6: the code and .specs/shop-core after the required tasks of single mode.
         No commit, as in that run. spec.py plays the documents of shop-core/, so a change of the state format needs no new fixture.
expenses: expense reports with modules to reuse (settings, errors, retry, file checks) and three offline cloud SDKs.
         The history gives the reason of each module.
assets-app: the asset storage of eval 1, mostly rewritten after the run. Evals 3 to 23 change it. It has no .specs folder. One commit.
parcels: the desk of a parcel shop, with planted weaknesses, for the security scan. Standard library only. Two weaknesses, one key in the
         code, and one query that looks unsafe and is safe. tests/test_scan.py also uses it. One commit.
expenses-upload/<gate>: expenses, and .specs/upload-service at the open gate requirements, design or tasks.
         expenses-upload/ holds the artifacts and the answers of the user, from the old eval 40 in the old iteration-27, corrected by hand.
         spec.py plays them up to the gate, so a change of the state format needs no new fixture.
asset-storage/<gate>: an empty repository, and .specs/asset-storage at the open gate requirements.
invoices-go/<gate>: a small Go service with a handmade queue, and .specs/invoice-email at the open gate requirements.
         The plugin has no stack table for Go. No test builds the service, so it has no go.sum.
orders-refund/<gate>: an order service with DDD + Hexagonal, a worker and a payment provider, and .specs/order-refund at the open gate
         requirements. The API writes one JSON line for each request. The worker and the calls to outside write none.
desk/<variant>: the loan desk of a library, for the evals of the verify-<app> skill. Standard library only, so it starts in the
         sandbox. desk-data.json is the data of the developer: Git ignores it, and a verify run must not change it.
         cli: a command line. web: a web page. playwright: web, with Playwright tests. broken: cli, which does not start.
         skill: cli, with a good verify-desk skill.
done/<spec>: expenses, with the code and the artifacts of a finished run in one commit, for the evals of spec-adr. done/ holds copies of
         real runs. done/upload-service/adr also has an older, accepted ADR that the spec contradicts (adr/). The runs: upload-service (old iteration-34, old eval 40), remove-expense (old iteration-42, old eval 58) and rate-lookup-fix (old iteration-39, old eval 52).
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
}
LIMIT = """        active = [l for l in self._loans.values() if l.member_id == member_id and l.returned is None]
        if len(active) >= MAX_LOANS:
            raise LoanError(f"loan limit reached: {member_id}")
"""
MIN_FEE = "max(days_late, 1)"

SAVED = {  # fixture folder: the spec, its workflow, the request, and for each gate the words that approve it
    "expenses-upload": (
        "upload-service",
        "requirements-first",
        (
            "Build an upload service that is able to upload to multiple cloud providers, "
            "and that is easy to maintain if another provider is added in the future."
        ),
        {
            "understanding": "Yes, that is correct.",
            "requirements": "Yes, I approve requirements.md. No analysis.",
            "design": "Yes, I approve design.md.",
            "tasks": "I approve tasks.md.",
        },
    ),
}
SAVED["shop-core"] = (
    "shop-core",
    "requirements-first",
    (
        "Build a small web shop for guests: a catalog with search, a cart for each session, a checkout with a fake payment, "
        "the order history, and seed data with 20 products in 4 categories."
    ),
    {
        "understanding": "Yes, the intent is correct.",
        "requirements": "Yes, approved. No analysis.",
        "design": "Yes, the design is approved.",
        "tasks": "I approve tasks.md. Use single mode.",
    },
)
SAVED["asset-storage"] = (
    "asset-storage",
    "requirements-first",
    (
        "Build an assets storage system that has a dashboard that allow user to upload assets like images or videos. "
        "The system should include a image/video processor before uploading to cloud bucket. The image/video process should not block "
        "user experience (need to separate I/O and CPU bound work) to other features. The system shall allow user to view, delete and "
        "download the asset. Only the asset owner can view/delete/download it (authorization). The asset's url should not be permanent "
        "(it should has ttl)."
    ),
    {"understanding": "Yes, that is correct.", "requirements": "Yes, I approve requirements.md. No analysis."},
)
SAVED["invoices-go"] = (
    "invoice-email",
    "requirements-first",
    (
        "Our deploys lose the emails of invoices. Send each invoice email also after a restart or a failure of the mail server, "
        "and send one reminder each morning for an invoice that is not paid."
    ),
    {"understanding": "Yes, that is correct.", "requirements": "Yes, I approve requirements.md. No analysis."},
)
SAVED["orders-refund"] = (
    "order-refund",
    "requirements-first",
    (
        "The staff makes each refund by hand at the page of the payment provider. Let them ask our order service for the refund of a "
        "paid order, and give the money back also if the provider is down for some time."
    ),
    {"understanding": "Yes, that is correct.", "requirements": "Yes, I approve requirements.md. No analysis."},
)
LIBRARIES = """
| Need | Choice | Why |
|---|---|---|
| Server | FastAPI | The manifest has it |
| Dashboard | React | The manifest has it |
| Database | PostgreSQL | The queue is a table of the same database |
| Lint | None | The user wants no tool in this change |
| Format | None | The user wants no tool in this change |
"""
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


def empty(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-q", "-b", "main")


def invoices_go(repo: Path) -> None:
    shutil.copytree(FIXTURES / "invoices-go/app", repo, dirs_exist_ok=True)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "Send each invoice by email\n\nThe queue keeps the answer fast.", date="2026-09-14")


def orders_refund(repo: Path) -> None:
    ignored = shutil.ignore_patterns("__pycache__", ".venv", ".*_cache")  # a developer can have started the app here
    shutil.copytree(FIXTURES / "orders-refund/app", repo, dirs_exist_ok=True, ignore=ignored)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    message = "Add the order service\n\nThe rules change often, so they need tests with no database."
    git(repo, "commit", "-q", "-m", message, date="2026-11-09")


def shop_app(repo: Path) -> None:
    ignored = ("__pycache__", ".venv", "node_modules", ".next", ".*_cache")  # a developer can have started the app here
    shutil.copytree(FIXTURES / "shop", repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns(*ignored))
    git(repo, "init", "-q", "-b", "main")


def shop(repo: Path) -> None:
    """The spec after its required tasks. The code is there, so no test runs again: only the state gets the results."""
    saved_spec(repo, "shop-core", "tasks")
    run, quote = flow(repo, "shop-core"), SAVED["shop-core"][3]["tasks"]
    run("optional", "none", "--quote", "No optional tests.")
    run("approve", "--quote", quote)
    run("mode", "single", "--quote", quote)
    path = repo / ".specs/shop-core/.flow/state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    for task in state["tasks"].values():
        if task["kind"] != "final":
            task.update(status="done", **({"skipped": True} if task["kind"] == "e2e" else {}))
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def expenses(repo: Path) -> None:
    shutil.copytree(FIXTURES / "expenses", repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    git(repo, "init", "-q", "-b", "main")
    for date, message, paths in EXPENSES:
        git(repo, "add", *paths)
        git(repo, "commit", "-q", "-m", message, date=date)


def assets_app(repo: Path) -> None:
    ignored = (
        ".venv",
        "node_modules",
        "dist",
        "var",
        "__pycache__",
        ".*_cache",
    )  # a developer can have started the app here
    shutil.copytree(FIXTURES / "assets-app", repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns(*ignored))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    message = "Add the asset storage\n\nA worker makes the copies, so a large video never makes a page slow."
    git(repo, "commit", "-q", "-m", message, date="2026-12-07")


def parcels(repo: Path) -> None:
    shutil.copytree(FIXTURES / "parcels", repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    message = "Add the parcel desk\n\nMembers asked at the desk for their parcels each day."
    git(repo, "commit", "-q", "-m", message, date="2026-12-14")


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
    if variant == "skill":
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


def no_offers(repo: Path, *languages: str) -> None:
    """The user refused the companion skills and the missing tools, so no eval of another subject gets these questions."""
    names = ["standards", "verify", "design-approach", "scans"]
    names += [f"{language} {kind}" for language in languages or ("Python",) for kind in ("lint", "format", "types")]
    path = repo / ".specs/offers.json"
    path.parent.mkdir(exist_ok=True)
    no = {n: {"answer": "no", "quote": "No, not in this project.", "at": "2026-06-01T09:00:00Z"} for n in names}
    path.write_text(json.dumps(no, indent=2) + "\n", encoding="utf-8")


def saved_spec(repo: Path, fixture: str, gate: str) -> None:
    """Play the saved artifacts through spec.py, up to the open gate."""
    {"asset-storage": empty, "invoices-go": invoices_go, "orders-refund": orders_refund, "shop-core": shop_app}.get(
        fixture, expenses
    )(repo)
    new = fixture == "asset-storage"  # no source code exists
    if not new:
        no_offers(repo, *{"invoices-go": ["Go"], "shop-core": ["Python", "TypeScript"]}.get(fixture, ["Python"]))
    name, workflow, request, gates = SAVED[fixture]
    src, spec, run = FIXTURES / fixture, repo / ".specs" / name, flow(repo, name)
    answers = dict(part.split("\n", 1) for part in (src / "answers.txt").read_text().split("== ")[1:])
    run(
        "new",
        "--workflow",
        workflow,
        "--request",
        request,
        *["--new-project"] * new,
    )
    shutil.copy(src / "exploration.md", spec / ".flow/exploration/behavior.md")
    for phase, quote in gates.items():
        for block in answers.get(phase, "").strip().split("\n\n"):
            if block:
                run("log", block)
        if phase == "understanding":
            run("agree", (src / "understanding.md").read_text(), "--quote", quote)
            continue
        state = json.loads((spec / ".flow/state.json").read_text(encoding="utf-8"))
        # The saved design has the approach that the user selected.
        if phase == "design" and state["approach"] is None:
            own = src / "approach.md"
            text = f"Q: Do you want the approach and the stack of this design?\n{LIBRARIES}\nA: Yes, use them."
            run("approach", own.read_text(encoding="utf-8") if own.is_file() else text)
        shutil.copy(src / f"{phase}.md", spec / f"{phase}.md")
        run("gate")
        if phase == gate:
            return
        run("approve", "--quote", quote)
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
        "fresh",
        "shop",
        "expenses",
        "assets-app",
        "parcels",
        *(f"{f}/{g}" for f, v in SAVED.items() for g in v[3]),
        *(f"desk/{v}" for v in DESK),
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
    if kind.startswith(("steering/", "desk/", "done/", *(f"{f}/" for f in SAVED))):
        fixture, part = kind.split("/", 1)
        if fixture in SAVED:
            saved_spec(repo, fixture, part)
        else:
            {"steering": steering, "desk": desk, "done": done}[fixture](repo, part)
            no_offers(repo)
        print(repo)
        return 0
    if kind != "lending":
        {"fresh": fresh, "shop": shop, "expenses": expenses, "assets-app": assets_app, "parcels": parcels}[kind](repo)
        if kind not in ("fresh", "shop"):  # a new project gets the questions of its own round. shop() records its own
            no_offers(repo)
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
    no_offers(repo)
    print(repo)
    return 0


if __name__ == "__main__":
    sys.exit(main())

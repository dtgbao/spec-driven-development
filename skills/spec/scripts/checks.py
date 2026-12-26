"""Find the lint, format and type tools of a repository, and what has none.

Usage: python3 checks.py [repository]

CHECKS <area> lint=<tool> format=<tool> types=<tool>   "compiler": the compiler or the SDK does it. "none": no tool.
MISSING <area> <kind>                                  A gap that the user did not refuse before.
HOOK <tool>                                            The tool that runs checks before a commit, or none.

.specs/checks.json keeps each "no" of the user, so that no later spec asks again.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

KINDS = ("lint", "format", "types")
REFUSED = ".specs/checks.json"
COMPILER = "compiler"
HOOKS = ("lefthook", "husky", "pre-commit", "simple-git-hooks")
# The area: the files that show it, and the words that show each tool in a manifest, a settings file or a CI file.
AREAS: dict[str, tuple[str, dict[str, str]]] = {
    "JavaScript": (
        r"\.(?:[cm]?[jt]s|[jt]sx|vue|svelte)$",
        {"lint": "oxlint eslint biome", "format": "oxfmt prettier biome dprint", "types": "typescript"},
    ),
    "Python": (
        r"\.py$",
        {"lint": "ruff flake8 pylint", "format": "ruff black yapf", "types": "mypy ty pyright basedpyright"},
    ),
    "Kotlin": (r"\.kts?$", {"lint": "detekt", "format": "ktlint ktfmt spotless", "types": COMPILER}),
    "Swift": (r"\.swift$", {"lint": "swiftlint", "format": "swift-format swiftformat", "types": COMPILER}),
    "Dart": (r"\.dart$", {"lint": "flutter_lints very_good_analysis lints", "format": COMPILER, "types": COMPILER}),
    "Rust": (r"\.rs$", {"lint": COMPILER, "format": COMPILER, "types": COMPILER}),
    "C#": (r"\.cs$", {"lint": COMPILER, "format": "csharpier", "types": COMPILER}),
}
SETTINGS = re.compile(
    r"(?:^|/)(?:package\.json|pyproject\.toml|setup\.cfg|tox\.ini|requirements[\w.-]*\.txt|Pipfile|uv\.lock"
    r"|[\w.-]+\.gradle(?:\.kts)?|libs\.versions\.toml|Package\.swift|pubspec\.yaml|analysis_options\.yaml|Cargo\.toml"
    r"|[\w.-]+\.csproj|dotnet-tools\.json|Makefile|justfile|lefthook\.ya?ml|\.pre-commit-config\.yaml"
    r"|\.github/workflows/[\w.-]+\.ya?ml|\.gitlab-ci\.yml)$"
)
SETTING_NAME = re.compile(  # a settings file whose name is the tool
    r"(?:^|/)\.?(oxlint|oxfmt|eslint|prettier|biome|dprint|ruff|flake8|pylint|mypy|ty|swiftlint|swift-format|swiftformat"
    r"|csharpier|detekt|lefthook|husky)(?:rc)?(?:\.config)?(?:[./]|$)"
)


def repo_files(root: Path) -> list[str]:
    r = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root, capture_output=True, text=True, check=False
    )
    return [f for f in r.stdout.split("\0") if f and not f.startswith(".specs/") and "node_modules/" not in f]


def words_of_settings(root: Path, files: list[str]) -> set[str]:
    """Each name in the manifests and the settings, for example "ruff" or "@biomejs/biome"."""
    found: set[str] = set()
    for f in files:
        if m := SETTING_NAME.search(f):
            found.add(m[1])
        if SETTINGS.search(f) and (root / f).is_file():
            text = (root / f).read_text(encoding="utf-8", errors="replace").lower()
            found |= set(re.findall(r"[a-z][a-z0-9_-]*", text))
    return found


def find(root: Path, files: list[str] | None = None) -> dict[str, dict[str, str]]:
    """The tool of each kind, for each area that the repository has. An empty value is a gap."""
    files = repo_files(root) if files is None else files
    words = words_of_settings(root, files)
    out = {}
    for area, (pattern, tools) in AREAS.items():
        code = [f for f in files if re.search(pattern, f) and not re.search(r"\.config\.[cm]?[jt]s$|\.gradle\.kts$", f)]
        if not code:
            continue
        out[area] = {
            kind: names if names == COMPILER else next((n for n in names.split() if n in words), "")
            for kind, names in tools.items()
        }
        if area == "JavaScript" and not any(re.search(r"\.[cm]?tsx?$", f) for f in code):
            out[area]["types"] = COMPILER  # a project with no TypeScript: a new language is not a missing tool
    return out


def hook(root: Path, files: list[str] | None = None) -> str:
    words = words_of_settings(root, repo_files(root) if files is None else files)
    return next((h for h in HOOKS if h in words), "")


def refused(root: Path) -> dict[str, dict]:
    path = root / REFUSED
    try:
        return json.loads(path.read_text(encoding="utf-8"))["no"] if path.is_file() else {}
    except ValueError, KeyError, TypeError:
        return {}


def missing(root: Path, files: list[str] | None = None) -> list[str]:
    """Each gap that the user did not refuse, for example "Python types"."""
    no = refused(root)
    gaps = [f"{area} {kind}" for area, tools in find(root, files).items() for kind in KINDS if not tools[kind]]
    return [g for g in gaps if g not in no]


def lines(root: Path, files: list[str] | None = None) -> list[str]:
    out = [
        f"CHECKS {area} " + " ".join(f"{kind}={tools[kind] or 'none'}" for kind in KINDS)
        for area, tools in find(root, files).items()
    ]
    return out + [f"MISSING {gap}" for gap in missing(root, files)] + [f"HOOK {hook(root, files) or 'none'}"]


if __name__ == "__main__":
    print("\n".join(lines(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())))

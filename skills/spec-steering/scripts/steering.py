#!/usr/bin/env python3
"""Find the project types and versions, search skills.sh, and lint a coding-standards skill and a README. Standard library only.

  steering.py detect [ROOT] [--json]
  steering.py folder HARNESS
  steering.py skills QUERY... [--standards] [--owner OWNER] [--min 1000] [--limit 5] [--json]
  steering.py index SKILL_DIR [--write]
  steering.py rules SKILL_DIR [--files PATH...] [--topics NAME...]
  steering.py split SKILL_DIR
  steering.py lint SKILL_DIR [--root REPO] [--json]
  steering.py readme README [--root REPO] [--json]

skills output: SKILL <installs> <source>@<skill> <GitHub URL> [OWNER], or SKIP <installs> <source>@<skill> <reason>.
OWNER: the GitHub owner or repository has the name of a query word, for example fastapi/fastapi for "fastapi".
--standards: QUERY is a framework. Search "<framework> coding standards", "<framework> best practices" and "<framework>".
  Keep the skills with the framework in their name or owner, and print the best 3.
index: print "## How to Use" and "## Rules" from the rule files. --write puts them at the end of SKILL.md.
rules: print RULE <id> (<impact>) <title> for the files, which can be new files. --topics gives the topics that have a kind of
  task and no glob.
split: change the old layout (references/<topic>.md) to one file for each rule.
readme: lint a project overview of templates/README.md. REPO is the Git root of README by default.
lint output: file:line severity RULE message. Exit code: 0 no error, 1 one or more errors, 2 wrong usage or no network.
"""

from __future__ import annotations

import argparse
import contextlib
import gzip
import http.client
import itertools
import json
import re
import signal
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Any

TOPICS = Path(__file__).resolve().parents[1] / "topics.md"
NAME = "coding-standards"
OLD_NAME = "coding-standard"  # the name of the skill before 2026-12-17
FOLDERS = {
    "claude": ".claude/skills",
    "codex": ".agents/skills",
    "copilot": ".github/skills",
    "devin": ".agents/skills",
    "shared": ".agents/skills",
}
TYPES = ["backend", "frontend", "web", "desktop", "mobile", "library"]
SKIP = {
    ".git",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "out",
    "target",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".output",
    "Pods",
    "DerivedData",
    ".gradle",
    "coverage",
    ".specs",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".turbo",
    ".cache",
    ".expo",
}
DEPTH = 5
IMPACT = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
SECTIONS = ["When to Apply", "How to Use", "Rules"]
AREAS = {"all": "All areas", "be": "Backend", "fe": "Frontend", "mobile": "Mobile", "desktop": "Desktop"}
TOPICS_LINE = "The order is the priority. Each area line has the globs of its files, or a kind of task."
OLD_SECTIONS = ["Product", "Tech Stack", "Stack", "Structure"]  # the sections of SKILL.md before 2026-12-17
WORDS = 20  # the most words in one sentence (ASD-STE100)
HEAD_LINES = 60  # the lines of SKILL.md before its index
RULE_LINES = 120  # the size warning for one rule file
SEARCH = "https://skills.sh/api/search"  # the endpoint of `npx skills find`. It needs no token
MIN_INSTALLS = 1000  # the limit of the find-skills skill
STANDARDS = ("coding standards", "best practices", "")  # the searches of --standards: "<framework> <words>"
TRIES = 3  # the tries of one search, for a reply that a proxy cuts
WINDOW = 20  # the first results of the index. Further down, a popular skill of another subject can rank first
# hosts that are not evidence: forums, blogs, skill indexes, link shorteners. A subdomain matches too
NOT_EVIDENCE = [
    "stackoverflow.com",
    "stackexchange.com",
    "medium.com",
    "dev.to",
    "reddit.com",
    "skills.sh",
    "surge.sh",
    "bit.ly",
    "t.co",
    "goo.gl",
    "tinyurl.com",
]
URL = re.compile(r"https?://[^\s<>`|)\]]+")

# dependency name -> project type. Names are lowercase, with "-" for "_".
DEPS = {
    "backend": [
        "express",
        "fastify",
        "@nestjs/core",
        "koa",
        "hono",
        "@hapi/hapi",
        "django",
        "fastapi",
        "flask",
        "starlette",
        "aiohttp",
        "sanic",
        "litestar",
        "github.com/gin-gonic/gin",
        "github.com/labstack/echo",
        "github.com/gofiber/fiber",
        "github.com/go-chi/chi",
        "axum",
        "actix-web",
        "rocket",
        "warp",
        "rails",
        "sinatra",
        "hanami",
        "laravel/framework",
        "symfony/framework-bundle",
        "slim/slim",
    ],
    "frontend": ["react", "vue", "svelte", "@angular/core", "solid-js", "preact", "lit"],
    "web": ["next", "nuxt", "@remix-run/react", "@sveltejs/kit", "astro", "gatsby", "@react-router/dev"],
    "desktop": ["electron", "@tauri-apps/api", "@tauri-apps/cli", "tauri", "pyside6", "pyqt5", "pyqt6", "wxpython"],
    "mobile": ["react-native", "expo", "@capacitor/core", "@nativescript/core"],
    "library": ["github.com/spf13/cobra", "github.com/urfave/cli", "clap"],
}
DEP_TYPE = {d: t for t, names in DEPS.items() for d in names}
# libraries that set many rules, so their docs matter too. detect prints a STACK line for each of them
LIBS = [
    "typescript",
    "tailwindcss",
    "vite",
    "vitest",
    "jest",
    "@playwright/test",
    "playwright",
    "@tanstack/react-query",
    "zod",
    "prisma",
    "drizzle-orm",
    "sqlalchemy",
    "pydantic",
    "alembic",
    "pytest",
    "djangorestframework",
    "celery",
    "gorm.io/gorm",
    "tokio",
    "serde",
    "diesel",
    "sqlx",
]
# (glob, kind) of the files that hold rules, or that a reference cites
CONFIGS = [
    ("**/.editorconfig", "format"),
    ("**/.prettierrc*", "format"),
    ("**/prettier.config.*", "format"),
    ("**/rustfmt.toml", "format"),
    ("**/biome.json*", "lint"),
    ("**/.eslintrc*", "lint"),
    ("**/eslint.config.*", "lint"),
    ("**/ruff.toml", "lint"),
    ("**/.ruff.toml", "lint"),
    ("**/.flake8", "lint"),
    ("**/.golangci.y*ml", "lint"),
    ("**/.swiftlint.yml", "lint"),
    ("**/detekt.yml", "lint"),
    ("**/clippy.toml", "lint"),
    ("**/mypy.ini", "types"),
    ("**/tsconfig*.json", "types"),
    ("**/.pre-commit-config.yaml", "hooks"),
    ("**/commitlint.config.*", "git"),
    (".github/workflows/*.y*ml", "ci"),
    (".gitlab-ci.yml", "ci"),
    (".circleci/config.yml", "ci"),
    ("azure-pipelines.yml", "ci"),
    ("Jenkinsfile", "ci"),
    ("**/Dockerfile", "deploy"),
    ("**/docker-compose*.y*ml", "deploy"),
    ("**/compose*.y*ml", "deploy"),
    ("**/*.tf", "deploy"),
    ("AGENTS.md", "guide"),
    ("**/AGENTS.md", "guide"),
    ("CLAUDE.md", "guide"),
    ("CONTRIBUTING.md", "guide"),
    ("CODING_STANDARDS.md", "guide"),
    ("README.md", "guide"),
    (".github/copilot-instructions.md", "guide"),
    (".github/pull_request_template.md", "git"),
    (".github/CODEOWNERS", "git"),
    ("CODEOWNERS", "git"),
    (".cursor/rules/*", "guide"),
    (".kiro/steering/*.md", "guide"),
    ("docs/**/*guideline*.md", "guide"),
    ("docs/**/*convention*.md", "guide"),
    ("docs/**/*standard*.md", "guide"),
    (".claude/skills/*/SKILL.md", "skill"),
    (".agents/skills/*/SKILL.md", "skill"),
    (".github/skills/*/SKILL.md", "skill"),
]


class Stop(Exception):
    pass


def repo_root(start: Path) -> Path:
    r = subprocess.run(
        ["git", "-C", str(start), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False
    )
    return Path(r.stdout.strip()) if r.returncode == 0 else start.resolve()


def walk(root: Path):
    """Each file to DEPTH folders, without the folders in SKIP."""
    stack = [(root, 0)]
    while stack:
        folder, depth = stack.pop()
        try:
            items = sorted(folder.iterdir())
        except OSError:
            continue
        for p in items:
            if p.is_dir() and not p.is_symlink():
                if p.name not in SKIP and depth < DEPTH and not p.name.endswith(".xcodeproj"):
                    stack.append((p, depth + 1))
                if p.name.endswith(".xcodeproj"):
                    yield p
            elif p.is_file():
                yield p


def norm(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def py_name(spec: str) -> str:
    m = re.match(r"\s*([A-Za-z0-9_.\-]+)", spec)
    return norm(m.group(1)) if m else ""


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def signals(p: Path) -> list[tuple[str, str]]:
    """(type, signal) for one manifest. A manifest with no app signal gives ("", "")."""
    text, out = read(p), []
    name = p.name

    def deps(names):
        for d in names:
            if norm(d) in DEP_TYPE:
                out.append((DEP_TYPE[norm(d)], norm(d)))

    if name == "package.json":
        with contextlib.suppress(ValueError):
            data = json.loads(text)
            deps(k for key in ("dependencies", "devDependencies", "peerDependencies") for k in data.get(key) or {})
            if data.get("bin"):
                out.append(("library", "bin"))
    elif name in ("pyproject.toml", "Cargo.toml"):
        with contextlib.suppress(tomllib.TOMLDecodeError):
            data = tomllib.loads(text)
            if name == "pyproject.toml":
                project = data.get("project", {})
                specs = list(project.get("dependencies", []))
                specs += [s for group in project.get("optional-dependencies", {}).values() for s in group]
                specs += list(data.get("tool", {}).get("poetry", {}).get("dependencies", {}))
                deps(py_name(s) for s in specs)
                if project.get("scripts"):
                    out.append(("library", "project.scripts"))
            else:
                deps(data.get("dependencies", {}))
                if data.get("bin") or (p.parent / "src/main.rs").is_file() and not out:
                    out.append(("library", "bin"))
    elif re.fullmatch(r"requirements.*\.txt", name):
        deps(py_name(line) for line in text.splitlines() if line.strip() and not line.lstrip().startswith(("#", "-")))
    elif name == "go.mod":
        deps(m.group(1) for m in re.finditer(r"^\s*(?:require\s+)?([\w./-]+)\s+v\d", text, re.MULTILINE))
        deps(
            re.sub(r"/v\d+$", "", d)
            for d in re.findall(r"^\s*(?:require\s+)?([\w./-]+/v\d+)\s+v\d", text, re.MULTILINE)
        )
    elif name == "pubspec.yaml" and re.search(r"^\s+sdk:\s*flutter\b", text, re.MULTILINE):
        out.append(("mobile", "flutter"))
        if any((p.parent / d).is_dir() for d in ("macos", "windows", "linux")):
            out.append(("desktop", "flutter desktop"))
    elif name == "pom.xml" or name.startswith("build.gradle"):
        for pattern, kind in (
            (r"spring-boot", "backend"),
            (r"io\.ktor", "backend"),
            (r"quarkus", "backend"),
            (r"micronaut", "backend"),
            (r"com\.android\.application", "mobile"),
        ):
            if re.search(pattern, text):
                out.append((kind, pattern.replace("\\", "")))
    elif name.endswith(".csproj"):
        for pattern, kind in (
            (r'Sdk="Microsoft\.NET\.Sdk\.Web"', "backend"),
            (r"<UseWPF>true", "desktop"),
            (r"<UseWindowsForms>true", "desktop"),
            (r"<UseMaui>true", "mobile"),
            (r"<UseMaui>true", "desktop"),
            (r"Components\.WebAssembly", "frontend"),
        ):
            if re.search(pattern, text):
                out.append((kind, re.sub(r"[\\<>\"]|true", "", pattern)))
    elif name == "Gemfile":
        deps(re.findall(r"""^\s*gem\s+["']([\w-]+)["']""", text, re.MULTILINE))
    elif name == "composer.json":
        with contextlib.suppress(ValueError):
            deps(json.loads(text).get("require") or {})
    elif name == "Package.swift" and ".executable(" in text:
        out.append(("library", "executable"))
    elif name.endswith(".xcodeproj"):
        pbx = read(p / "project.pbxproj")
        if "SDKROOT = iphoneos" in pbx:
            out.append(("mobile", "iphoneos"))
        if "SDKROOT = macosx" in pbx:
            out.append(("desktop", "macosx"))
    else:
        return []
    return out or [("", "")]


def pep508(spec: str) -> tuple[str, str]:
    m = re.match(r"\s*([A-Za-z0-9_.\-]+)\s*(?:\[[^\]]*\])?\s*([^;]*)", spec)
    spec = m.group(2).strip().replace(" ", "") if m else ""
    return (norm(m.group(1)), spec[2:] if re.fullmatch(r"==[\w.+-]+", spec) else spec) if m else ("", "")


def specs(p: Path) -> dict[str, str]:
    """Dependency name -> version spec of one manifest, and the language: python, node, go, php."""
    text, name, out = read(p), p.name, {}

    def put(items):
        for k, v in items:
            if isinstance(v, dict):
                v = v.get("version", "")
            if k and isinstance(v, str):
                out.setdefault(norm(k), v.strip())

    with contextlib.suppress(ValueError, tomllib.TOMLDecodeError, AttributeError):
        if name == "package.json":
            data = json.loads(text)
            put(
                (k, v)
                for key in ("dependencies", "devDependencies", "peerDependencies")
                for k, v in (data.get(key) or {}).items()
            )
            put([("node", (data.get("engines") or {}).get("node", ""))])
        elif name == "pyproject.toml":
            data = tomllib.loads(text)
            project = data.get("project", {})
            reqs = list(project.get("dependencies", [])) + [
                s for g in project.get("optional-dependencies", {}).values() for s in g
            ]
            put(pep508(s) for s in reqs)
            put(data.get("tool", {}).get("poetry", {}).get("dependencies", {}).items())
            put([("python", project.get("requires-python", ""))])
        elif re.fullmatch(r"requirements.*\.txt", name):
            put(pep508(line) for line in text.splitlines() if line.strip() and not line.lstrip().startswith(("#", "-")))
        elif name == "Cargo.toml":
            put(tomllib.loads(text).get("dependencies", {}).items())
        elif name == "go.mod":
            put(
                (re.sub(r"/v\d+$", "", m.group(1)), m.group(2))
                for m in re.finditer(r"^\s*(?:require\s+)?([\w./-]+)\s+(v[\w.+-]+)", text, re.MULTILINE)
            )
            put((m.group(1), m.group(2)) for m in re.finditer(r"^(go)\s+([\d.]+)\s*$", text, re.MULTILINE))
        elif name == "Gemfile":
            put(re.findall(r"""^\s*gem\s+["']([\w-]+)["'](?:\s*,\s*["']([^"']+)["'])?""", text, re.MULTILINE))
        elif name == "composer.json":
            put((json.loads(text).get("require") or {}).items())
    return out


def locked(folder: Path) -> tuple[dict[str, str], str]:
    """Exact versions from the lock file next to a manifest: (name -> version, lock file name)."""
    lock = folder / "package-lock.json"
    if lock.is_file():
        with contextlib.suppress(ValueError, AttributeError):
            packages = json.loads(read(lock)).get("packages") or {}
            return {
                norm(k.split("node_modules/")[-1]): v.get("version", "")
                for k, v in packages.items()
                if k.count("node_modules/") == 1 and isinstance(v, dict)
            }, lock.name
    for name in ("uv.lock", "poetry.lock", "Cargo.lock"):
        lock = folder / name
        if lock.is_file():
            with contextlib.suppress(tomllib.TOMLDecodeError):
                return {
                    norm(x.get("name", "")): x.get("version", "") for x in tomllib.loads(read(lock)).get("package", [])
                }, name
    lock = folder / "Gemfile.lock"
    if lock.is_file():
        return {
            norm(m.group(1)): m.group(2) for m in re.finditer(r"^    ([\w-]+) \(([^)]+)\)", read(lock), re.MULTILINE)
        }, lock.name
    return {}, ""


def stack(root: Path, found: list[dict], manifests: list[str]) -> list[dict]:
    """One row for each signal dependency, main library and language of each manifest: the exact version if a lock
    file has it, else the spec."""
    out, seen = [], set()
    for path in manifests:
        p = root / path
        if p.is_dir():
            continue
        spec, (exact, lock) = specs(p), locked(p.parent)
        names = [f["signal"] for f in found if f["path"] == path and f["signal"] in spec]
        names += [n for n in LIBS if n in spec and n not in names]
        names += [n for n in ("python", "node", "go", "php") if spec.get(n)]
        for n in names:
            version, src = (exact[n], (Path(path).parent / lock).as_posix()) if exact.get(n) else (spec[n] or "?", path)
            if (n, version, src) not in seen:
                seen.add((n, version, src))
                out.append({"name": n, "version": version, "path": src})
    return out


MANIFEST = re.compile(
    r"package\.json|pyproject\.toml|Cargo\.toml|requirements.*\.txt|go\.mod|pubspec\.yaml|pom\.xml|"
    r"build\.gradle(\.kts)?|.+\.csproj|Gemfile|composer\.json|Package\.swift|.+\.xcodeproj"
)


def topics() -> dict[str, list[dict]]:
    """Project type -> rows of topics.md."""
    out: dict[str, list[dict]] = {}
    kind = None
    for line in read(TOPICS).splitlines():
        if line.startswith("## "):
            kind = line[3:].strip()
            out[kind] = []
        elif kind and line.startswith("|") and not re.match(r"\|\s*(Topic|-+)\s*\|", line):
            cells = [c.strip() for c in line.strip("|").split("|")]
            out[kind].append({"topic": cells[0], "cover": cells[1], "evidence": cells[2]})
    return out


def present(root: Path) -> list[str]:
    folders = dict.fromkeys(FOLDERS.values())
    return [f"{f}/{n}" for f in folders for n in (NAME, OLD_NAME) if (root / f / n / "SKILL.md").is_file()]


def detect(root: Path) -> dict:
    found, configs, manifests = [], [], []
    for p in walk(root):
        rel = p.relative_to(root).as_posix()
        if MANIFEST.fullmatch(p.name):
            manifests.append(rel)
            for kind, sig in signals(p):
                if kind:
                    found.append({"type": kind, "signal": sig, "path": rel})
    for pattern, kind in CONFIGS:
        for p in sorted(root.glob(pattern)):
            parts = p.relative_to(root).parts
            if kind == "skill" and parts[-2] in (NAME, OLD_NAME):
                continue  # the coding-standards skill itself is the SKILL line
            if p.is_file() and not SKIP.intersection(parts[:-1]) and len(parts) <= DEPTH + 1:
                configs.append({"kind": kind, "path": p.relative_to(root).as_posix()})
    configs = list({c["path"]: c for c in configs}.values())
    kinds = {f["type"] for f in found}
    if not kinds - {"library"} and manifests:
        kinds.add("library")
        if not found:
            found.append({"type": "library", "signal": "no app framework", "path": "."})
    if "web" in kinds:
        kinds.add("frontend")
    table = topics()
    order = ["all"] + [t for t in TYPES if t in kinds]
    return {
        "root": str(root),
        "types": found,
        "stack": stack(root, found, manifests),
        "topics": {t: [r["topic"] for r in table.get(t, [])] for t in order},
        "configs": configs,
        "skills": present(root),
    }


# --- skills.sh


def search(query: str, owner: str | None = None) -> list[dict]:
    """The skills of skills.sh that match the query. The only network call of this script.
    The request asks for gzip: about 3 KB, not 16 KB, because a sandbox proxy can cut a long stream. It sends no
    "limit": a limit changes the order of the index.
    A cut or closed reply gets 2 more tries. An offline network or a bad status stops at once."""
    params = {"q": query, **({"owner": owner} if owner else {})}
    req = urllib.request.Request(
        f"{SEARCH}?{urllib.parse.urlencode(params)}", headers={"User-Agent": "spec-steering", "Accept-Encoding": "gzip"}
    )
    error: Exception | None = None
    for attempt in range(TRIES):
        if attempt:
            time.sleep(attempt)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                body = r.read()
                if (r.headers.get("Content-Encoding") or "").lower() == "gzip":
                    body = gzip.decompress(body)
            data = json.loads(body.decode("utf-8"))
            return (data.get("skills") or []) if isinstance(data, dict) else []
        except urllib.error.URLError as e:  # offline, a blocked host or an HTTP error: a retry does not help
            raise Stop(f"the search of skills.sh failed: {e}. Continue with the code and the official docs only.")
        except (http.client.HTTPException, ConnectionError, TimeoutError, EOFError, OSError, ValueError) as e:
            error = e  # a cut reply: IncompleteRead, RemoteDisconnected, a reset, a cut gzip or JSON body
    raise Stop(
        f"the search of skills.sh failed after {TRIES} tries: {type(error).__name__}: {error}. "
        "Continue with the code and the official docs only."
    )


def alnum(text) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def clean(text) -> str:
    return re.sub(r"[^\w./@:-]", "", str(text or ""))[:120]  # a name from the index is data: no control characters


def rank(
    found: list[dict], query: str = "", minimum: int = MIN_INSTALLS, limit: int = 5, window: int = WINDOW
) -> list[dict]:
    """The best skills of the index. The index sorts by relevance: take its first WINDOW results, then sort them.
    A skill of the framework's own GitHub owner comes first, then the most installs. A skill is kept if its source
    is a GitHub repository and it has enough installs. A popular skill from another host is a SKIP row, because it
    can copy a known name. A skill with too few installs is not in the list. The list stops after `limit` kept skills."""
    words = {norm(w) for w in re.findall(r"[\w.-]+", query)}
    rows: list[dict[str, Any]] = []
    for s in [x for x in found if isinstance(x, dict)][:window]:
        source, name, installs = (
            clean(s.get("source")),
            clean(s.get("skillId") or s.get("name")),
            int(s.get("installs") or 0),
        )
        github = re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+", source)
        owner = bool(github) and bool(words & {norm(x) for x in source.split("/")})
        if installs < minimum:
            continue
        why = "" if github else "not a GitHub source"
        rows.append(
            {
                "status": "SKIP" if why else "SKILL",
                "installs": installs,
                "skill": f"{source}@{name}",
                "url": "" if why else f"https://github.com/{source}",
                "owner": owner,
                "reason": why,
            }
        )
    out, kept = [], 0
    for r in sorted(rows, key=lambda r: (not r["owner"], -r["installs"])):
        if kept >= limit:
            break
        kept += r["status"] == "SKILL"
        out.append(r)
    return out


def standards(framework: str, owner: str | None = None, minimum: int = MIN_INSTALLS, limit: int = 3) -> list[dict]:
    """The skills for the coding standards of one framework. Each search of STANDARDS gives its first WINDOW results.
    A popular skill of another subject, for example a code review skill, is not in the list: the name of the skill or
    a part of its source must contain the framework. A skill of more than one search counts once. Then rank() sorts
    them, with the framework as the owner word."""
    word = alnum(framework)
    seen, found = set(), []
    for words in STANDARDS:
        for s in [x for x in search(f"{framework} {words}".strip(), owner) if isinstance(x, dict)][:WINDOW]:
            key = (s.get("source"), s.get("skillId") or s.get("name"))
            parts = [alnum(x) for x in str(s.get("source") or "").split("/")]
            if word and key not in seen and (word in alnum(key[1]) or word in parts):
                seen.add(key)
                found.append(s)
    return rank(found, framework, minimum, limit, window=len(found))


# --- lint


@dataclass
class Finding:
    file: str
    line: int
    severity: str
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.file}:{self.line} {self.severity} {self.rule} {self.message}"


def body_lines(text: str) -> list[tuple[int, str, bool]]:
    """(line number, text, inside a code fence)."""
    out, fence = [], None
    for n, line in enumerate(text.splitlines(), 1):
        m = re.match(r"\s*(```+|~~~+)", line)
        if fence:
            out.append((n, line, True))
            if m and m.group(1).startswith(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            out.append((n, line, True))
            continue
        out.append((n, line, False))
    return out


def table_at(lines, start: int) -> list[tuple[int, list[str]]]:
    """The rows of the first table after index start: (line, cells). The first row is the header."""
    rows = []
    for n, line, fenced in lines[start:]:
        if fenced:
            break
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append((n, cells))
        elif rows:
            break
    return rows


SECRETS = [
    r"AKIA[0-9A-Z]{16}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"gh[pousr]_[A-Za-z0-9]{36}",
    r"sk-[A-Za-z0-9_-]{20,}",
    r"xox[abprs]-[A-Za-z0-9-]{10,}",
    r"""(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*["'][^"'\s]{8,}["']""",
]


def glob_error(g: str) -> str:
    if g.startswith("/") or re.match(r"[A-Za-z]:", g):
        return "is an absolute path. Use a path from the repository root"
    if "\\" in g or " " in g:
        return "has a space or a backslash"
    if g.count("[") != g.count("]") or g.count("{") != g.count("}"):
        return "has a bracket with no pair"
    return ""


def expand(g: str) -> list[str]:
    m = re.search(r"\{([^{}]*)\}", g)
    return [x for part in m.group(1).split(",") for x in expand(g[: m.start()] + part + g[m.end() :])] if m else [g]


def matches(root: Path, g: str) -> bool:
    for pattern in expand(g):
        for p in root.glob(pattern):
            if not SKIP.intersection(p.relative_to(root).parts):
                return True
    return False


OPEN_MSG = (
    "a skill holds rules only. Ask the user each open item, then write a rule or nothing. "
    "Put a bug or a debt into the report, not into the skill."
)


# --- the layout: SKILL.md, rules/_topics.md and rules/<topic>/<area>-<rule>.md


@dataclass
class Topic:
    name: str  # the folder in rules/
    title: str
    line: int
    areas: dict[str, tuple[int, str]]  # area -> (line, its globs or its kind of task)


@dataclass
class Rule:
    id: str  # <topic>/<file name>, for example error-handling/be-missing-row
    path: Path
    topic: str
    area: str
    title: str
    impact: str


def rule_files(folder: Path) -> list[Path]:
    return sorted(p for p in (folder / "rules").rglob("*.md") if p.name != "_topics.md")


def old_files(folder: Path) -> list[Path]:
    """The references of the layout before 2026-12-26: one file for each topic."""
    return sorted((folder / "references").rglob("*.md"))


def frontmatter(text: str) -> tuple[dict[str, str], int]:
    """(the fields, the number of its lines)."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        return {}, 0
    return {k: v.strip().strip("\"'") for k, v in re.findall(r"^([\w-]+):[ \t]*(.*)$", m[1], re.MULTILINE)}, m[0].count(
        "\n"
    )


def rule_area(stem: str) -> str:
    """The area is the first word of the file name. A rule with no such word holds for all areas."""
    first, _, rest = stem.partition("-")
    return first if rest and first in AREAS and first != "all" else "all"


def parse_topics(folder: Path) -> tuple[list[Topic], list[tuple[int, str]]]:
    """The topics of rules/_topics.md in their order, and what is wrong with the file."""
    file = folder / "rules/_topics.md"
    if not file.is_file():
        return [], [(1, "rules/_topics.md does not exist. It has the order and the areas of the topics.")]
    out: list[Topic] = []
    bad = []
    for n, line, fenced in body_lines(read(file)):
        if fenced or not line.strip():
            continue
        if line.startswith("## "):
            m = re.fullmatch(r"## ([a-z0-9]+(?:-[a-z0-9]+)*): (\S.*)", line.rstrip())
            if not m:
                bad.append(
                    (n, 'a topic heading must be "## <folder>: <Title>", for example "## data-access: Data access".')
                )
            elif any(t.name == m[1] for t in out):
                bad.append((n, f"the topic {m[1]} is already in the file."))
            else:
                out.append(Topic(m[1], m[2], n, {}))
        elif line.startswith("- ") and out:
            m = re.fullmatch(r"- ([a-z]+):(.*)", line.rstrip())
            if not m or m[1] not in AREAS:
                bad.append(
                    (
                        n,
                        f'an area line must be "- <area>: <globs, or a kind of task>". The areas are {", ".join(AREAS)}.',
                    )
                )
            elif not m[2].strip():
                bad.append((n, f"the area {m[1]} has no glob and no kind of task. Then no agent gets its rules."))
            else:
                out[-1].areas[m[1]] = (n, m[2].strip())
    return out, bad


def parse_rules(folder: Path) -> list[Rule]:
    out = []
    for p in rule_files(folder):
        meta, _ = frontmatter(read(p))
        topic = p.parent.name
        out.append(
            Rule(f"{topic}/{p.stem}", p, topic, rule_area(p.stem), meta.get("title", ""), meta.get("impact", ""))
        )
    return out


def globs(text: str) -> list[str]:
    return re.findall(r"`([^`]+)`", text)


def rules_for(folder: Path, files: list[str], names: list[str]) -> list[Rule]:
    """The rules for these files, which can be new files. A name gives the areas of a topic that have no glob, for
    example the rules for a commit message."""
    areas = set()
    for t in parse_topics(folder)[0]:
        for area, (_, text) in t.areas.items():
            patterns = [x for g in globs(text) for x in expand(g)]
            if any(PurePosixPath(f).full_match(g) for f in files for g in patterns) or not patterns and t.name in names:
                areas.add((t.name, area))
    return sorted_rules(folder, [r for r in parse_rules(folder) if (r.topic, r.area) in areas])


def sorted_rules(folder: Path, rules: list[Rule]) -> list[Rule]:
    topic = {t.name: k for k, t in enumerate(parse_topics(folder)[0])}
    level = lambda r: IMPACT.index(r.impact) if r.impact in IMPACT else len(IMPACT)
    return sorted(rules, key=lambda r: (topic.get(r.topic, len(topic)), list(AREAS).index(r.area), level(r), r.id))


# --- the checks


def lint(folder: Path, root: Path | None = None) -> list[Finding]:
    out: list[Finding] = []
    skill = folder / "SKILL.md"
    if not skill.is_file():
        raise Stop(f"{folder} has no SKILL.md.")

    def add(path: Path, line: int, rule: str, message: str, severity: str = "error"):
        out.append(Finding(path.relative_to(folder).as_posix(), line, severity, rule, message))

    lint_skill(folder, skill, add)
    if old_files(folder):
        add(
            skill,
            1,
            "OLD_LAYOUT",
            "references/ has one file for each topic. The layout is now one file for each rule. "
            "Run steering.py split <folder>, then check each rule with the user.",
        )
        return out  # the other checks read the new layout
    topics_ = lint_topics(folder, root, add)
    seen: dict[str, str] = {}
    for r in parse_rules(folder):
        lint_rule(folder, r, topics_, seen, add)
    for p in [skill, *sorted((folder / "rules").rglob("*.md"))]:
        text = read(p)
        for pattern in SECRETS:
            for m in re.finditer(pattern, text):
                line = text.count("\n", 0, m.start()) + 1
                add(p, line, "SECRET", "looks like a secret. Remove it. The skill is part of the repository.")
    return out


def lint_skill(folder: Path, skill: Path, add) -> None:
    text = read(skill)
    lines = body_lines(text)
    meta, front = frontmatter(text)
    if meta.get("name") != NAME:
        old = OLD_NAME in (meta.get("name"), folder.name)
        more = f" Rename the folder {OLD_NAME}/ to {NAME}/ too." if old else ""
        add(skill, 1, "FRONTMATTER", f'needs the line "name: {NAME}" in the frontmatter.{more}')
    if not meta.get("description"):
        add(skill, 1, "FRONTMATTER", "needs a description. It tells the agent when to read the skill.")
    elif len(meta["description"]) > 1024:
        add(skill, 1, "FRONTMATTER", "has a description longer than 1,024 characters.")
    heads = {line[3:].strip(): (i, n) for i, (n, line, f) in enumerate(lines) if not f and line.startswith("## ")}
    old_layout = bool(old_files(folder))
    for name in SECTIONS:
        if name not in heads and not old_layout:
            add(skill, 1, "SECTION_MISSING", f'has no section "## {name}".')
    for name in OLD_SECTIONS:
        if name in heads:
            add(
                skill, heads[name][1], "OLD_SECTION", f'"## {name}": remove it. The sections are {", ".join(SECTIONS)}.'
            )
    if "Open" in heads:
        add(skill, heads["Open"][1], "OPEN_SECTION", OPEN_MSG, "warning")
    if "When to Apply" in heads:
        i, n = heads["When to Apply"]
        part = [line for _, line, f in lines[i + 1 :] if not f]
        part = part[: next((k for k, x in enumerate(part) if x.startswith("## ")), len(part))]
        if not any(re.match(r"- \S", x) for x in part):
            add(
                skill,
                n,
                "WHEN_LIST",
                "needs one bullet for each task of this repository that needs the rules, "
                'for example "- Add or change an API endpoint".',
            )
    index_at = heads.get("How to Use")
    lint_sentences(skill, lines[front : index_at[0] if index_at else len(lines)], add)
    if index_at and index_at[1] > HEAD_LINES:
        add(skill, index_at[1], "SIZE", f"has more than {HEAD_LINES} lines before the index. Move a rule to rules/.")
    if index_at and not old_layout:
        have = [x.rstrip() for x in text.splitlines()[index_at[1] - 1 :]]
        want = [x.rstrip() for x in render_index(folder).splitlines()]
        if have != want:
            k = next((k for k, (a, b) in enumerate(zip(have, want)) if a != b), min(len(have), len(want)))
            add(
                skill,
                index_at[1] + k,
                "INDEX_STALE",
                '"## How to Use" and "## Rules" differ from the rule files. '
                "Run steering.py index <folder> --write. Do not edit the two sections by hand.",
            )


def lint_topics(folder: Path, root: Path | None, add) -> dict[str, Topic]:
    file = folder / "rules/_topics.md"
    found, bad = parse_topics(folder)
    for n, message in bad:
        add(file, n, "TOPIC_FORM", message)
    used = {(r.topic, r.area) for r in parse_rules(folder)}
    for t in found:
        if not t.areas:
            add(file, t.line, "TOPIC_FORM", f'{t.name} has no area line, for example "- all: `src/**/*.py`".')
        for area, (n, text) in t.areas.items():
            if (t.name, area) not in used:
                add(file, n, "TOPIC_FORM", f"no rule of {t.name} is for the area {area}. Remove the line.")
            for g in globs(text):
                if why := glob_error(g):
                    add(file, n, "GLOB", f"`{g}` {why}.")
                elif root and not matches(root, g):
                    add(file, n, "GLOB_NO_MATCH", f"`{g}` matches no file in {root}.", "warning")
    return {t.name: t for t in found}


def lint_rule(folder: Path, r: Rule, topics_: dict[str, Topic], seen: dict[str, str], add) -> None:
    p, text = r.path, read(r.path)
    parts = p.relative_to(folder / "rules").parts
    if len(parts) != 2 or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p.stem):
        add(
            p,
            1,
            "RULE_FILE",
            "must be rules/<topic>/<area>-<rule>.md, in lowercase with hyphens. A rule for all areas has no area.",
        )
    elif r.topic not in topics_:
        add(p, 1, "RULE_FILE", f'rules/_topics.md has no topic "## {r.topic}: <Title>".')
    elif topics_[r.topic].areas and r.area not in topics_[r.topic].areas:
        add(p, 1, "RULE_FILE", f"the topic {r.topic} has no line for the area {r.area} in rules/_topics.md.")
    if not r.title:
        add(p, 1, "RULE_TITLE", 'needs "title: <the rule, as an instruction>" in the frontmatter.')
    elif r.title.lower() in seen:
        add(p, 1, "RULE_TITLE", f"{seen[r.title.lower()]} has the same title. Keep one rule.")
    elif len(re.findall(r"`[^`]*`|\S+", r.title)) > WORDS:
        add(p, 1, "RULE_TITLE", f"the title has more than {WORDS} words.")
    seen.setdefault(r.title.lower(), r.id)
    if r.impact not in IMPACT:
        add(p, 1, "RULE_IMPACT", f'needs "impact: <level>" in the frontmatter. The levels are {", ".join(IMPACT)}.')
    if len(text.splitlines()) > RULE_LINES:
        add(
            p,
            RULE_LINES,
            "SIZE",
            f"has more than {RULE_LINES} lines. A file has one rule, with short examples.",
            "warning",
        )
    lines = body_lines(text)[frontmatter(text)[1] :]
    for n, line, f in lines:
        if f or not line.startswith("#"):
            continue
        if line.strip() == "## Open":
            add(p, n, "OPEN_SECTION", OPEN_MSG, "warning")
        elif line.strip() != "## Reference":
            add(p, n, "RULE_HEADING", 'the only heading is "## Reference". The frontmatter has the title.')
    ref_at = next((i for i, (_, line, f) in enumerate(lines) if not f and line.strip() == "## Reference"), None)
    listed = lint_reference_list(p, lines, ref_at, add)
    block = lines[:ref_at]
    lint_sentences(p, block, add)
    for n, line, f in block:
        if f:
            continue
        if line.startswith("**Evidence:**"):
            add(
                p,
                n,
                "EVIDENCE_LINE",
                'a rule has no Evidence line. Put each outside page into "## Reference".',
                "warning",
            )
        for url in urls_in(line):
            doc_source(p, n, url, add)
            if url not in listed:
                add(p, n, "REFERENCE_MISSING", f'{url} is not in "## Reference".')
    label = next((k for k, (_, line, f) in enumerate(block) if not f and line.startswith("**Incorrect")), len(block))
    why = [(n, line) for n, line, f in block[:label] if not f and line.strip() and not line.startswith("**Evidence:**")]
    if not why:
        add(p, 1, "RULE_WHY", "needs bullets before the examples: what goes wrong without the rule, and the reason.")
    if para := next((n for n, line in why if not re.match(r"- \S|  |#", line)), None):
        add(p, para, "RULE_BULLET", 'write each idea as a "- " bullet, one idea on each line.')
    if 0 < label < len(block) and block[label - 1][1].strip():
        add(
            p,
            block[label][0],
            "RULE_PARAGRAPH",
            'put an empty line before "**Incorrect". Else Markdown joins two lines.',
        )
    lint_examples(p, block, add)


def urls_in(line: str) -> list[str]:
    return [u.rstrip(".,;:") for u in URL.findall(line)]


def doc_source(p: Path, line: int, url: str, add) -> None:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if not url.startswith("https://"):
        add(p, line, "DOC_SOURCE", f"{url} is not https. Cite the https page of the official docs.")
    elif any(host == h or host.endswith("." + h) for h in NOT_EVIDENCE):
        add(p, line, "DOC_SOURCE", f"{url}: {host} is not evidence. Cite the official docs.")


def lint_reference_list(p: Path, lines, ref_at, add) -> set[str]:
    """Check "## Reference": the last section, one "- <title>: <https URL>" item for each outside page."""
    if ref_at is None:
        return set()
    n = lines[ref_at][0]
    if any(not f and line.startswith("## ") for _, line, f in lines[ref_at + 1 :]):
        add(p, n, "REFERENCE_LIST", '"## Reference" must be the last section.')
    listed: set[str] = set()
    items = [(m, line) for m, line, f in lines[ref_at + 1 :] if not f and line.strip() and not line.startswith("## ")]
    if not items:
        add(p, n, "REFERENCE_LIST", '"## Reference" is empty. Remove it, or list each outside page.')
    for m, line in items:
        urls = urls_in(line)
        if not re.match(r"- \S.*: \S+$", line) or len(urls) != 1:
            add(p, m, "REFERENCE_LIST", 'each item must be "- <title>: <URL>", with one URL.')
        for url in urls:
            doc_source(p, m, url, add)
            listed.add(url)
    return listed


def lint_examples(p: Path, block, add) -> None:
    labels = [
        (i, m.group(1), m.group(2))
        for i, (_, line, f) in enumerate(block)
        if not f and (m := re.match(r"\*\*(Incorrect|Correct)\s*(?:\((.*)\))?:\*\*\s*$", line))
    ]
    if [k for _, k, _ in labels] != ["Incorrect", "Correct"]:
        add(
            p,
            1,
            "RULE_EXAMPLE",
            'needs one "**Incorrect (<reason>):**" example, then one "**Correct (<reason>):**" example.',
        )
        return
    for i, kind, why in labels:
        if not (why or "").strip():
            add(p, block[i][0], "RULE_EXAMPLE", f"the {kind} label needs a reason in parentheses.")
        nxt = next(((line, f) for _, line, f in block[i + 1 :] if line.strip()), ("", False))
        if not nxt[1]:
            add(p, block[i][0], "RULE_EXAMPLE", f"a code block must follow the {kind} label.")


def lint_sentences(p: Path, lines, add) -> None:
    """ASD-STE100: WORDS words or fewer in each sentence of the prose. Code, tables and headings do not count."""
    for n, line, fenced in lines:
        t = line.strip()
        if fenced or not t or t.startswith(("|", "<!--", "#")):
            continue
        t = re.sub(r"^[-*]\s+|\*\*", "", t)
        for sentence in re.split(r"(?<=[.!?])\s+", t):
            k = len(re.findall(r"`[^`]*`|\S+", sentence))
            if k > WORDS:
                add(
                    p,
                    n,
                    "LONG_SENTENCE",
                    f"has a sentence of {k} words. Use {WORDS} words or fewer, and one idea in each sentence.",
                )


# --- index: "## How to Use" and "## Rules" of SKILL.md, made from the rule files

HOW_TO_USE = """## How to Use

1. Find each topic below that has your files or your task on an area line.
2. Obey each rule of that area. A rule line is the full rule.
3. Open `rules/<ID>.md` for the reason, an incorrect example and a correct example.
"""


def render_index(folder: Path) -> str:
    """One line for each rule, in the order of rules/_topics.md. An agent selects the rules here, and opens few files."""
    found = sorted_rules(folder, parse_rules(folder))
    out = [HOW_TO_USE, "## Rules"]
    for t in parse_topics(folder)[0]:
        out += ["", f"### {t.title}"]
        for area, label in AREAS.items():
            rules = [r for r in found if (r.topic, r.area) == (t.name, area)]
            if rules:
                applies = t.areas.get(area, (0, "?"))[1]
                out += ["", f"{label}: {applies}", "", *(f"- `{r.id}` ({r.impact}) - {r.title}" for r in rules)]
    return "\n".join(out) + "\n"


def write_index(folder: Path) -> None:
    skill = folder / "SKILL.md"
    if not skill.is_file():
        raise Stop(f"{folder} has no SKILL.md.")
    if old_files(folder):
        raise Stop(f"{folder} has the old layout with references/. Run steering.py split {folder} first.")
    text = read(skill)
    m = re.search(r"^## (?:How to Use|Topics|Rules|Quick Reference)[ \t]*$", text, re.MULTILINE)
    head = re.sub(r"\n*Generated by spec-steering from commit \w+\.\s*$", "\n", text[: m.start()] if m else text)
    skill.write_text(head.rstrip("\n") + "\n\n" + render_index(folder), encoding="utf-8")


# --- split: from references/<topic>.md, the layout before 2026-12-26, to one file for each rule

ACRONYMS = {"api", "cli", "ui", "ux", "seo", "i18n", "a11y", "ipc", "ota", "ci", "cd", "sql", "orm"}
OLD_AREAS = {"backend": "be", "frontend": "fe", "web": "fe", "mobile": "mobile", "desktop": "desktop"}
OLD_TOPIC_HEAD = ["topic", "read when you touch", "or when you", "file"]  # the Topics table before 2026-12-17


def topic_title(stem: str) -> str:
    """The name of a topic from its file name: api-standards -> API standards."""
    words = " ".join(w.upper() if w in ACRONYMS else w for w in stem.split("-"))
    return words[:1].upper() + words[1:]


def old_applies(text: str) -> dict[str, str]:
    """reference path or rule ID -> its "Applies to" text, from the tables of an old SKILL.md."""
    out: dict[str, str] = {}
    lines = body_lines(text)
    at = next((i for i, (_, line, f) in enumerate(lines) if not f and line.strip() == "## Topics"), None)
    rows = table_at(lines, at) if at is not None else []
    if rows and [c.lower() for c in rows[0][1]] == OLD_TOPIC_HEAD:
        for _, cells in rows[1:]:
            if len(cells) == 4:
                out[cells[3].strip("`")] = ", or when you ".join(x for x in cells[1:3] if x)
    current = None
    for _, line, f in lines:
        if not f and line.startswith("#"):
            current = None
        elif not f and line.startswith("Applies to:"):
            current = line.split(":", 1)[1].strip()
        elif not f and current and (m := re.match(r"- `([^`]+)`", line)):
            out[m[1]] = current
    return out


def split(folder: Path) -> list[Path]:
    """Write one file for each rule, and remove references/. The text of each rule stays the same."""
    files = old_files(folder)
    if not files:
        raise Stop(f"{folder} has no references/. Its layout is not old.")
    r = subprocess.run(
        ["git", "-C", str(folder), "status", "--porcelain", "--", "."], capture_output=True, text=True, check=False
    )
    if r.returncode == 0 and r.stdout.strip():
        raise Stop(f"{folder} has changes with no commit. Commit them first, because split removes references/.")
    skill = read(folder / "SKILL.md")
    applies, order = old_applies(skill), re.findall(r"references/(?:[\w-]+/)?([\w.-]+)\.md", skill)
    found: dict[str, dict[str, str]] = {}
    new: dict[Path, str] = {}
    for p in files:
        rel, text = p.relative_to(folder).as_posix(), read(p)
        lines = body_lines(text)
        area = "all" if p.parent.name == "references" else OLD_AREAS.get(p.parent.name, "all")
        heads = [
            (i, m)
            for i, (_, line, f) in enumerate(lines)
            if not f and (m := re.match(r"## `([^`]+)`:\s*(.*?)(?:\s*\(([A-Z]+)\))?\s*$", line))
        ]
        if not heads:
            raise Stop(f'{rel} has no rule heading "## `<id>`: <rule>". Move its rules by hand.')
        own = next(
            (line.split(":", 1)[1].strip() for _, line, f in lines if not f and line.startswith("Applies to:")), ""
        )
        own = own or applies.get(rel) or next((applies[m[1]] for _, m in heads if m[1] in applies), "")
        found.setdefault(p.stem, {})[area] = own or topic_title(p.stem).lower()
        ref_at = next(
            (i for i, (_, line, f) in enumerate(lines) if not f and line.strip() == "## Reference"), len(lines)
        )
        pages = [line for _, line, f in lines[ref_at + 1 :] if not f and line.startswith("- ")]
        for (i, m), end in zip(heads, [*(i for i, _ in heads[1:]), ref_at]):
            body = "\n".join(line for _, line, _ in lines[i + 1 : end]).strip()
            old = re.search(r"^\*\*Impact:\*\* ([A-Z]+)\.[ \t]*(.*)$", body, re.MULTILINE)
            if old:
                body = body.replace(old[0], f"- {old[2]}" if old[2] else "").strip()
            words = m[1].split("-")[1 if p.parent.name == "references" else 2 :] or [m[1]]
            name = "-".join([area, *words] if area != "all" else words)
            target = folder / "rules" / p.stem / f"{name}.md"
            if target in new or target.exists():
                raise Stop(f"two rules have the path {target.relative_to(folder)}. Rename one rule in {rel}.")
            impact = m[3] or (old[1] if old else "MEDIUM")
            tail = f"\n\n## Reference\n\n{chr(10).join(pages)}" if pages else ""
            new[target] = f"---\ntitle: {m[2]}\nimpact: {impact}\n---\n\n{body}{tail}\n"
    rank_ = {t: k for k, t in reversed(list(enumerate(order)))}
    parts = [
        "\n".join([f"## {t}: {topic_title(t)}", "", *(f"- {a}: {found[t][a]}" for a in AREAS if a in found[t])])
        for t in sorted(found, key=lambda t: (rank_.get(t, len(rank_)), t))
    ]
    for path, text in new.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (folder / "rules/_topics.md").write_text("\n\n".join(["# Topics", TOPICS_LINE, *parts]) + "\n", encoding="utf-8")
    for p in files:
        p.unlink()
    for d in sorted((d for d in (folder / "references").rglob("*") if d.is_dir()), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    if not any((folder / "references").iterdir()):
        (folder / "references").rmdir()
    write_index(folder)
    return list(new)


# --- readme: the project overview of templates/README.md

README_ORDER = [
    "Core concepts",
    "Environments",
    "Users and roles",
    "Project structure",
    "Tech stack",
    "Commands",
    "Configuration",
]
README_NEEDED = ["Project structure", "Tech stack", "Commands"]
POINTER = "Project overview: README.md"
TREE = re.compile(r"^((?:[│|] {3}| {4})*)[├└]── (.+)$")
SCRIPT_ARG = re.compile(r"[\w./-]+\.(?:py|sh|js|mjs|cjs|ts|rb|pl)")
PLACEHOLDER = re.compile(r"[<>*?{}$]|\.\.\.|…")


def readme_sections(lines) -> dict[str, tuple[int, int, int]]:
    """'## ' heading -> (index of the heading, line number, index of the end of the section)."""
    heads = [(i, n, line[3:].strip()) for i, (n, line, f) in enumerate(lines) if not f and line.startswith("## ")]
    return {
        name.lower(): (i, n, heads[k + 1][0] if k + 1 < len(heads) else len(lines))
        for k, (i, n, name) in enumerate(heads)
    }


def fences(lines, start: int, end: int) -> list[list[tuple[int, str]]]:
    """The code blocks between two indexes: [(line number, text)] without the fence lines."""
    out, block = [], None
    for n, line, fenced in lines[start:end]:
        if fenced and re.match(r"\s*(```|~~~)", line):
            if block is None:
                block = []
            else:
                out.append(block)
                block = None
        elif block is not None:
            block.append((n, line))
    return out


def tree_paths(block: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """(line, path from the repository root) for each entry of a tree. The first line without a branch is the root."""
    out, stack = [], []
    for n, line in block:
        m = TREE.match(line.rstrip())
        if not m:
            continue
        depth = len(m.group(1)) // 4
        name = m.group(2).split("#")[0].strip().split()[0] if m.group(2).split("#")[0].strip() else ""
        stack = stack[:depth] + [name.rstrip("/")]
        if name and not PLACEHOLDER.search("/".join(stack)):
            out.append((n, "/".join(stack)))
    return out


def command_paths(line: str) -> list[str]:
    """The relative files that a command line calls: ./run.sh, python3 scripts/x.py."""
    line = line.split(" #")[0].strip().removeprefix("$ ")
    if not line or line.startswith("#"):
        return []
    out = []
    for part in re.split(r"&&|\|\||;|\|", line):
        words = [w for w in part.split() if not re.fullmatch(r"\w+=\S*", w)]
        if words and words[0].startswith(("./", "../")):
            out.append(words[0])
        out += [w for w in words[1:] if SCRIPT_ARG.fullmatch(w) and not w.startswith(("/", "-", "~"))]
    return [w for w in out if not PLACEHOLDER.search(w)]


def readme_lint(readme: Path, root: Path) -> list[Finding]:
    out: list[Finding] = []
    if not readme.is_file():
        raise Stop(f"{readme} is not a file.")

    def put(path: Path, line: int, rule: str, message: str, severity: str = "error"):
        rel = (
            path.resolve().relative_to(root.resolve()).as_posix()
            if path.resolve().is_relative_to(root.resolve())
            else str(path)
        )
        out.append(Finding(rel, line, severity, rule, message))

    lines = body_lines(read(readme))
    title = next((k for k, (_, line, f) in enumerate(lines) if not f and line.startswith("# ")), None)
    secs = readme_sections(lines)
    first = min((s[0] for s in secs.values()), default=len(lines))
    if title is None or title > first:
        put(readme, 1, "README_SECTION", 'needs a title "# <Product name>" before the first section.')
    elif not any(
        line.strip() and not line.startswith(("#", "<!--")) for _, line, f in lines[title + 1 : first] if not f
    ):
        put(
            readme,
            lines[title][0],
            "README_SECTION",
            "needs one paragraph under the title: what the product does, and for whom.",
        )
    for name in README_NEEDED:
        if name.lower() not in secs:
            put(readme, 1, "README_SECTION", f'has no section "## {name}".')
    known = [(secs[s.lower()][0], secs[s.lower()][1], s) for s in README_ORDER if s.lower() in secs]
    for (a, _, x), (b, n, y) in itertools.pairwise(known):
        if b < a:
            put(
                readme, n, "README_SECTION", f'"## {y}" comes before "## {x}". The order is: {", ".join(README_ORDER)}.'
            )

    if "project structure" in secs:
        i, _, end = secs["project structure"]
        for n, path in tree_paths(next(iter(fences(lines, i, end)), [])):
            if not (root / path).exists():
                put(readme, n, "TREE_PATH", f"`{path}` does not exist in {root}. Correct the tree, or remove the line.")
    if "commands" in secs:
        i, _, end = secs["commands"]
        for block in fences(lines, i, end):
            for n, line in block:
                for path in command_paths(line):
                    if not (root / path).is_file():
                        put(readme, n, "COMMAND_PATH", f"`{path}` does not exist in {root}. Correct the command.")
    if "tech stack" in secs:
        i, _, end = secs["tech stack"]
        part = [(n, line) for n, line, f in lines[i + 1 : end] if not f]
        for s in detect(root)["stack"]:
            if not re.fullmatch(r"v?\d+(\.\d+)*", s["version"]):
                continue  # a range is no version
            name = s["name"].split("/")[-1]
            want = s["version"].lstrip("v")
            # the version directly after the name: "Vue 3", "vue@3.5", "Python (3.14)". "Vue Router 5" is no Vue version
            pattern = re.compile(rf"(?<![\w@/-]){re.escape(name)}\**\s*(?:@|\()?\s*v?(\d+(?:\.\d+)*)\b", re.IGNORECASE)
            for n, line in part:
                m = pattern.search(line)
                if m and not (want == m.group(1) or want.startswith(m.group(1) + ".")):
                    said = line[m.start() : m.start() + len(name)]
                    put(readme, n, "STACK_VERSION", f"says {said} {m.group(1)}, but {s['path']} has {s['version']}.")

    guides = [root / g for g in ("AGENTS.md", "CLAUDE.md") if (root / g).is_file()]
    if not guides:
        put(root / "AGENTS.md", 1, "POINTER", f'does not exist. Create it with the line "{POINTER}".')
    for g in guides:
        text = read(g)
        if not re.search(r"(?<![\w/.-])README\.md", text) and not (g.name == "CLAUDE.md" and "@AGENTS.md" in text):
            put(g, 1, "POINTER", f'has no link to README.md. Add the line "{POINTER}".')
    return out


# --- commands


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("detect")
    d.add_argument("root", nargs="?", type=Path)
    d.add_argument("--json", action="store_true")
    f = sub.add_parser("folder")
    f.add_argument("harness", choices=list(FOLDERS))
    sk = sub.add_parser("skills", help="search skills.sh; keep GitHub sources with enough installs")
    sk.add_argument("query", nargs="+")
    sk.add_argument(
        "--standards", action="store_true", help="QUERY is a framework: search its coding standards and best practices"
    )
    sk.add_argument("--owner", help="only the skills of this GitHub owner")
    sk.add_argument("--min", type=int, default=MIN_INSTALLS, help="the minimum installs")
    sk.add_argument("--limit", type=int, help="the maximum SKILL lines: 5, or 3 with --standards")
    sk.add_argument("--json", action="store_true")
    ix = sub.add_parser("index", help="make How to Use and Rules of SKILL.md from the rule files")
    ix.add_argument("skill_dir", type=Path)
    ix.add_argument("--write", action="store_true", help="replace the two sections at the end of SKILL.md")
    rl = sub.add_parser("rules", help="the rules for the files of a change")
    rl.add_argument("skill_dir", type=Path)
    rl.add_argument("--files", nargs="*", default=[])
    rl.add_argument("--topics", nargs="*", default=[])
    sp = sub.add_parser("split", help="change the old layout to one file for each rule")
    sp.add_argument("skill_dir", type=Path)
    lt = sub.add_parser("lint")
    lt.add_argument("skill_dir", type=Path)
    lt.add_argument("--root", type=Path, help="the repository: check that each glob matches a file")
    lt.add_argument("--json", action="store_true")
    rd = sub.add_parser(
        "readme", help="lint a project overview: sections, tree paths, command paths, versions, pointer"
    )
    rd.add_argument("readme", type=Path)
    rd.add_argument("--root", type=Path, help="the repository. Default: the Git root of README")
    rd.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.command == "detect":
            r = detect(repo_root(a.root or Path.cwd()) if not a.root else a.root.resolve())
            if a.json:
                print(json.dumps(r, indent=1))
                return 0
            print(f"ROOT {r['root']}")
            for t in r["types"]:
                print(f"TYPE {t['type']} {t['signal']} {t['path']}")
            if not r["types"]:
                print("TYPE none: no manifest. Ask the user for the project type.")
            for s in r["stack"]:
                print(f"STACK {s['name']} {s['version']} {s['path']}")
            for kind, names in r["topics"].items():
                print(f"TOPICS {kind}: {', '.join(names)}")
            for c in r["configs"]:
                print(f"CONFIG {c['kind']} {c['path']}")
            print(f"SKILL {' '.join(r['skills']) or 'none'}")
        elif a.command == "skills":
            if a.owner and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", a.owner):
                raise Stop(f"--owner {a.owner} is not a GitHub owner.")
            query = " ".join(a.query)
            limit = a.limit or (3 if a.standards else 5)
            found = (
                standards(query, a.owner, a.min, limit)
                if a.standards
                else rank(search(query, a.owner), query, a.min, limit)
            )
            if a.json:
                print(json.dumps(found, indent=1))
                return 0
            for s in found:
                print(
                    f"{s['status']} {s['installs']} {s['skill']} {s['url'] or s['reason']}{' OWNER' if s['owner'] else ''}"
                )
            if not any(s["status"] == "SKILL" for s in found):
                print(
                    f"SKILL none: no GitHub skill with {a.min} or more installs. Use the code and the official docs only."
                )
        elif a.command == "index":
            if not (a.skill_dir / "SKILL.md").is_file():
                raise Stop(f"{a.skill_dir} has no SKILL.md.")
            if a.write:
                write_index(a.skill_dir)
                print(f"WROTE {a.skill_dir / 'SKILL.md'}")
            else:
                print(render_index(a.skill_dir), end="")
        elif a.command == "rules":
            if old_files(a.skill_dir) or not (a.skill_dir / "rules/_topics.md").is_file():
                raise Stop(f"{a.skill_dir} does not have the layout with rules/.")
            for x in rules_for(a.skill_dir, a.files, a.topics):
                print(f"RULE {x.id} ({x.impact}) {x.title}")
        elif a.command == "split":
            for x in split(a.skill_dir):
                print(f"WROTE {x.relative_to(a.skill_dir)}")
            print("Each rule has all the pages of its old file. Keep only the pages that the rule uses.")
        elif a.command == "folder":
            root = repo_root(Path.cwd())
            target = root / FOLDERS[a.harness] / NAME
            print(f"{'PRESENT' if (target / 'SKILL.md').is_file() else 'ABSENT'} {target}")
            r = subprocess.run(
                ["git", "-C", str(root), "check-ignore", "-v", "--no-index", str(target / "SKILL.md")],
                capture_output=True,
                text=True,
                check=False,
            )
            if r.returncode == 0:  # a global rule can ignore .claude/, and then the team never gets the skill
                print(
                    f"IGNORED by {r.stdout.split(chr(9))[0]}. Tell the user: commit with git add -f, or change the rule."
                )
        else:
            if a.command == "readme":
                found = readme_lint(a.readme, (a.root or repo_root(a.readme.resolve().parent)).resolve())
            else:
                found = lint(a.skill_dir, a.root.resolve() if a.root else None)
            if a.json:
                print(json.dumps([asdict(x) for x in found], indent=1, ensure_ascii=False))
            else:
                for x in found:
                    print(x)
            n = {s: sum(x.severity == s for x in found) for s in ("error", "warning")}
            print(f"errors={n['error']} warnings={n['warning']}", file=sys.stderr)
            return 1 if n["error"] else 0
        return 0
    except Stop as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    with contextlib.suppress(AttributeError, ValueError):  # "| head" must not cause a traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())

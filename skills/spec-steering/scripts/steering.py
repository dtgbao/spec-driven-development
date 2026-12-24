#!/usr/bin/env python3
"""Find the project types and versions, search skills.sh, and lint a coding-standards skill and a README. Standard library only.

  steering.py detect [ROOT] [--json]
  steering.py folder HARNESS
  steering.py skills QUERY... [--standards] [--owner OWNER] [--min 1000] [--limit 5] [--json]
  steering.py index SKILL_DIR [--write]
  steering.py lint SKILL_DIR [--root REPO] [--json]
  steering.py readme README [--root REPO] [--json]

skills output: SKILL <installs> <source>@<skill> <GitHub URL> [OWNER], or SKIP <installs> <source>@<skill> <reason>.
OWNER: the GitHub owner or repository has the name of a query word, for example fastapi/fastapi for "fastapi".
--standards: QUERY is a framework. Search "<framework> coding standards", "<framework> best practices" and "<framework>".
  Keep the skills with the framework in their name or owner, and print the best 3.
index: print "## How to Use", "## Topics" and "## Quick Reference" from the references. --write puts them at the end of SKILL.md.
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
from pathlib import Path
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
SECTIONS = ["When to Apply", "How to Use", "Topics", "Quick Reference"]
OLD_SECTIONS = ["Product", "Tech Stack", "Stack", "Structure"]  # the sections of SKILL.md before 2026-12-17
OLD_TOPIC_HEAD = ["topic", "read when you touch", "or when you", "file"]  # the Topics table before 2026-12-17
WORDS = 20  # the most words in one sentence (ASD-STE100)
SKILL_LINES = 500
FILE_CHARS = 40_000  # the size warning for one reference file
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
            out[kind].append({"topic": cells[0], "prefix": cells[1], "cover": cells[2], "evidence": cells[3]})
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


LANGS = {
    **dict.fromkeys(["py", "python"], "Python"),
    **dict.fromkeys(["ts", "tsx", "typescript", "js", "jsx", "javascript", "mjs"], "TypeScript"),
    "go": "Go",
    "rust": "Rust",
    "rs": "Rust",
    "java": "Java",
    "kotlin": "Kotlin",
    "kt": "Kotlin",
    "swift": "Swift",
    "ruby": "Ruby",
    "rb": "Ruby",
    "php": "PHP",
    "csharp": "C#",
    "cs": "C#",
    "dart": "Dart",
}
OPEN_MSG = (
    "a skill holds rules only. Ask the user each open item, then write a rule or nothing. "
    "Put a bug or a debt into the report, not into the skill."
)


def lint(folder: Path, root: Path | None = None) -> list[Finding]:
    out: list[Finding] = []
    skill = folder / "SKILL.md"
    if not skill.is_file():
        raise Stop(f"{folder} has no SKILL.md.")

    def add(path: Path, line: int, rule: str, message: str, severity: str = "error"):
        out.append(Finding(path.relative_to(folder).as_posix(), line, severity, rule, message))

    text = read(skill)
    lines = body_lines(text)
    head = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    meta = dict(re.findall(r"^([\w-]+):\s*(.*)$", head.group(1), re.MULTILINE)) if head else {}
    if meta.get("name") != NAME:
        old = (
            f" Rename the folder {OLD_NAME}/ to {NAME}/ too."
            if meta.get("name") == OLD_NAME or folder.name == OLD_NAME
            else ""
        )
        add(skill, 1, "FRONTMATTER", f'needs the line "name: {NAME}" in the frontmatter.{old}')
    if not meta.get("description", "").strip():
        add(
            skill,
            1,
            "FRONTMATTER",
            "needs a description in the frontmatter. It tells the agent when to read the skill.",
        )
    elif len(meta["description"]) > 1024:
        add(skill, 1, "FRONTMATTER", "has a description longer than 1,024 characters.")
    if len(text.splitlines()) > SKILL_LINES:
        add(skill, SKILL_LINES, "SIZE", f"has more than {SKILL_LINES} lines. Move a part to a reference.")
    heads = {line[3:].strip(): (i, n) for i, (n, line, f) in enumerate(lines) if not f and line.startswith("## ")}
    for name in SECTIONS:
        if name not in heads:
            add(skill, 1, "SECTION_MISSING", f'has no section "## {name}".')
    for name in OLD_SECTIONS:
        if name in heads:
            add(
                skill,
                heads[name][1],
                "OLD_SECTION",
                f'"## {name}": remove the section. SKILL.md has only '
                "When to Apply, How to Use, Topics and Quick Reference.",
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
    index_at = heads.get("How to Use") or heads.get("Topics")
    end = index_at[0] if index_at else len(lines)
    front = (
        next((i for i, (_, line, _) in enumerate(lines) if i and line.strip() == "---"), 0)
        if text.startswith("---")
        else -1
    )
    lint_sentences(skill, lines[front + 1 : end], add)
    if index_at:
        have = text.splitlines()[index_at[1] - 1 :]
        want = render_index(folder).splitlines()
        if [x.rstrip() for x in have] != [x.rstrip() for x in want]:
            k = next(
                (k for k, (a, b) in enumerate(zip(have, want)) if a.rstrip() != b.rstrip()), min(len(have), len(want))
            )
            add(
                skill,
                index_at[1] + k,
                "INDEX_STALE",
                '"## How to Use", "## Topics" and "## Quick Reference" differ '
                "from the references. Run steering.py index <folder> --write. Do not edit the three sections by hand.",
            )

    ids: dict[str, str] = {}
    prefixes: dict[str, str] = {}
    for p in [skill] + reference_files(folder):
        t = read(p)
        for pattern in SECRETS:
            for m in re.finditer(pattern, t):
                add(
                    p,
                    t.count("\n", 0, m.start()) + 1,
                    "SECRET",
                    "looks like a secret. Remove it. The skill is part of the repository.",
                )
        if p != skill:
            if len(t) > FILE_CHARS:
                add(p, 1, "SIZE", f"has more than {FILE_CHARS:,} characters. Split the topic.", "warning")
            lint_reference(p, t, add, ids, prefixes, root)
    return out


def reference_files(folder: Path) -> list[Path]:
    return sorted((folder / "references").rglob("*.md"))


def urls_in(line: str) -> list[str]:
    return [u.rstrip(".,;:") for u in URL.findall(line)]


def doc_source(p: Path, line: int, url: str, add) -> None:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if not url.startswith("https://"):
        add(p, line, "DOC_SOURCE", f"{url} is not https. Cite the https page of the official docs.")
    elif any(host == h or host.endswith("." + h) for h in NOT_EVIDENCE):
        add(
            p,
            line,
            "DOC_SOURCE",
            f"{url}: {host} is not evidence. Cite the official docs. An outside skill or a forum is a lead only.",
        )


def lint_reference(p: Path, text: str, add, ids: dict, prefixes: dict, root: Path | None) -> None:
    lines = body_lines(text)
    title = next(((i, n) for i, (n, line, f) in enumerate(lines) if not f and line.startswith("# ")), None)
    if not title:
        add(p, 1, "REF_TITLE", 'needs a title "# <Topic>".')
    rows = table_at(lines, title[0] if title else 0)
    index: list[tuple[int, str, str, str]] = []
    if not rows or [c.lower() for c in rows[0][1]] != ["id", "impact", "rule"]:
        add(p, 1, "RULE_INDEX", "needs the index table | ID | Impact | Rule | after the title.")
    else:
        for n, cells in rows[1:]:
            if len(cells) != 3:
                add(p, n, "RULE_INDEX", "needs 3 cells.")
                continue
            index.append((n, cells[0].strip("`"), cells[1], cells[2]))
    lint_applies(p, lines, title, rows, add, root)
    heads, head_level = [], {}
    for i, (n, line, f) in enumerate(lines):
        if not f and (m := re.match(r"## `([^`]+)`:\s*(.*?)(?:\s*\(([A-Za-z]+)\))?\s*$", line)):
            heads.append((i, n, m.group(1), m.group(2).strip()))
            head_level[m.group(1)] = m.group(3)
    sections = [
        (i, n, line[3:].strip())
        for i, (n, line, f) in enumerate(lines)
        if not f and line.startswith("## ") and not re.match(r"## `", line)
    ]
    for i, n, name in sections:
        if name == "Open":
            add(p, n, "OPEN_SECTION", OPEN_MSG, "warning")
        elif name != "Reference":
            add(
                p,
                n,
                "RULE_HEADING",
                'a rule heading must be "## `<id>`: <rule>". The only other section is "## Reference".',
            )
    ref_at = next((i for i, n, name in sections if name == "Reference"), None)
    listed = lint_reference_list(p, lines, ref_at, add)
    lint_sentences(p, lines[:ref_at], add)
    old_form = any(
        not f and line.startswith("**Evidence:**") for _, line, f in lines
    )  # warnings only, as EVIDENCE_LINE

    area = p.parent.name if p.parent.name != "references" else None
    name = f"{area}/{p.name}" if area else p.name
    for _, n, rid, _ in heads:
        words = 3 if area else 2  # an area file: <area>-<prefix>-<words>, for example be-err-missing-row
        if not re.fullmatch(rf"[a-z0-9]+(-[a-z0-9]+){{{words - 1},}}", rid):
            add(
                p,
                n,
                "RULE_ID",
                f"`{rid}` must be "
                + ("<area>-<prefix>-<words>" if area else "<prefix>-<words>")
                + ", in lowercase with hyphens.",
            )
            continue
        if rid in ids:
            add(p, n, "RULE_ID", f"`{rid}` is also in {ids[rid]}. Each ID must be unique.")
        ids.setdefault(rid, name)
        prefix = "-".join(rid.split("-")[: words - 1])
        if area:
            short = prefixes.setdefault(f"area:{area}", rid.split("-")[0])
            if rid.split("-")[0] != short:
                add(p, n, "RULE_ID", f'`{rid}` must start with "{short}-", the prefix of the area {area}/.')
        own = prefixes.setdefault(name, prefix)
        if prefix != own:
            add(p, n, "RULE_ID", f'`{rid}` must start with "{own}-", the prefix of this file.')
        owner = next((f for f, x in prefixes.items() if x == prefix and f != name and not f.startswith("area:")), None)
        if owner and own == prefix:
            add(p, n, "RULE_ID", f'the prefix "{prefix}" is also the prefix of {owner}.')
    langs = sorted({LANGS[x] for x in re.findall(r"^```(\w+)", text, re.MULTILINE) if x.lower() in LANGS})
    if not area and len(langs) > 1:
        add(
            p,
            1,
            "TOPIC_MIXED",
            f"has examples in {' and '.join(langs)}. If the rules belong to different areas, "
            "split the topic into references/<area>/<topic>.md, one file for each area.",
            "warning",
        )

    by_id = {h[2]: h for h in heads}
    for n, rid, impact, rule in index:
        if rid not in by_id:
            add(p, n, "RULE_INDEX", f'`{rid}` has no section "## `{rid}`: ...".')
        elif by_id[rid][3] != rule:
            add(p, n, "RULE_INDEX", f'`{rid}`: the index says "{rule}", the heading says "{by_id[rid][3]}".')
        if impact not in IMPACT:
            add(p, n, "RULE_IMPACT", f"`{rid}`: the impact must be one of {', '.join(IMPACT)}.")
    in_index = {r[1] for r in index}
    for _, n, rid, _ in heads:
        if index and rid not in in_index:
            add(p, n, "RULE_INDEX", f"`{rid}` has no row in the index table.")
    levels = [IMPACT.index(r[2]) for r in index if r[2] in IMPACT]
    if levels != sorted(levels):
        add(p, index[0][0], "RULE_ORDER", "sort the index from CRITICAL to LOW.")
    if [r[1] for r in index if r[1] in by_id] != [h[2] for h in heads if h[2] in in_index]:
        add(p, heads[0][1], "RULE_ORDER", "the rule sections must have the order of the index.")

    ends = [h[0] for h in heads[1:]] + [len(lines)]
    for (i, n, rid, _), end in zip(heads, ends):
        end = min([end] + [s for s, _, _ in sections if i < s])
        block = lines[i + 1 : end]
        plain = [(m, line) for m, line, f in block if not f]
        lint_level(p, rid, n, head_level.get(rid), plain, block, index, add)
        ev = next(((m, line) for m, line in plain if line.startswith("**Evidence:**")), None)
        if ev:
            add(
                p,
                ev[0],
                "EVIDENCE_LINE",
                f'`{rid}`: a rule has no Evidence line. Put each outside page into "## Reference".',
                "warning",
            )
        for m, line in plain:
            for url in urls_in(line):
                doc_source(p, m, url, add)
                if url not in listed and not old_form:
                    add(
                        p,
                        m,
                        "REFERENCE_MISSING",
                        f'`{rid}`: {url} is not in "## Reference". List each outside page there.',
                    )
        label = next((k for k, (m, line, f) in enumerate(block) if not f and line.startswith("**Incorrect")), None)
        if label and block[label - 1][1].strip():
            add(
                p,
                block[label][0],
                "RULE_PARAGRAPH",
                f'`{rid}`: put an empty line before "**Incorrect". Else Markdown joins it to the line above.',
            )
        lint_examples(p, rid, n, block, add)


def lint_level(p: Path, rid: str, n: int, level: str | None, plain, block, index, add) -> None:
    """The level at the end of the heading, then one or two sentences: what goes wrong without the rule."""
    row = next((r for r in index if r[1] == rid), None)
    old = next(((m, line) for m, line in plain if line.startswith("**Impact:**")), None)  # the form before 2026-12-16
    reason = ""
    if old:
        add(
            p,
            old[0],
            "IMPACT_LINE",
            f'`{rid}`: move the level into the heading, as "## `{rid}`: <rule> (<LEVEL>)". '
            "Keep the reason as a paragraph.",
            "warning",
        )
        m = re.match(r"\*\*Impact:\*\*\s*([A-Z]+)\.\s*(.*)$", old[1])
        level = level or (m.group(1) if m else None)
        reason = m.group(2).strip() if m else ""
    if not level:
        add(p, n, "RULE_IMPACT", f'`{rid}`: the heading needs the level at the end, as "## `{rid}`: <rule> (<LEVEL>)".')
    elif level not in IMPACT:
        add(p, n, "RULE_IMPACT", f"`{rid}`: the level must be one of {', '.join(IMPACT)}, in capitals.")
    elif row and row[2] != level:
        add(p, n, "RULE_IMPACT", f"`{rid}`: the index says {row[2]}, the heading says {level}.")
    label = next((k for k, (_, line, f) in enumerate(block) if not f and line.startswith("**Incorrect")), len(block))
    text = [
        (m, line)
        for m, line, f in block[:label]
        if not f and line.strip() and not line.startswith(("**Impact:**", "**Evidence:**"))
    ]
    if not text and not reason:
        add(
            p,
            n,
            "RULE_WHY",
            f"`{rid}` needs bullets under the heading: what goes wrong without the rule, and the reason.",
        )
    para = next((m for m, line in text if not re.match(r"- \S", line) and not line.startswith("  ")), None)
    if para:
        add(p, para, "RULE_BULLET", f'`{rid}`: write each idea as a "- " bullet, one idea on each line.')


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


def lint_examples(p: Path, rid: str, n: int, block, add) -> None:
    labels = [
        (i, m.group(1), m.group(2))
        for i, (_, line, f) in enumerate(block)
        if not f and (m := re.match(r"\*\*(Incorrect|Correct)\s*(?:\((.*)\))?:\*\*\s*$", line))
    ]
    kinds = [k for _, k, _ in labels]
    if kinds != ["Incorrect", "Correct"]:
        add(
            p,
            n,
            "RULE_EXAMPLE",
            f'`{rid}` needs one "**Incorrect (<reason>):**" example, then one "**Correct (<reason>):**" example.',
        )
        return
    for i, kind, why in labels:
        if not (why or "").strip():
            add(p, block[i][0], "RULE_EXAMPLE", f"`{rid}`: the {kind} label needs a reason in parentheses.")
        nxt = next(((line, f) for _, line, f in block[i + 1 :] if line.strip()), ("", False))
        if not nxt[1]:
            add(p, block[i][0], "RULE_EXAMPLE", f"`{rid}`: a code block must follow the {kind} label.")


def lint_applies(p: Path, lines, title, rows, add, root: Path | None) -> None:
    """The line "Applies to: <globs, or a kind of task>" between the title and the index table."""
    at = next(((n, line) for n, line, f in lines if not f and line.startswith("Applies to:")), None)
    if not at or (rows and at[0] > rows[0][0]):
        add(
            p,
            lines[title[0]][0] if title else 1,
            "APPLIES_TO",
            'needs the line "Applies to: <globs, or a kind of task>" '
            "between the title and the index table. steering.py index copies it into SKILL.md.",
        )
        return
    value = at[1].split(":", 1)[1].strip()
    if not value:
        add(
            p,
            at[0],
            "APPLIES_TO",
            'the "Applies to:" line is empty. Name the globs, or a kind of task. Else no agent reads the file.',
        )
    for g in re.findall(r"`([^`]+)`", value):
        why = glob_error(g)
        if why:
            add(p, at[0], "GLOB", f"`{g}` {why}.")
        elif root and not matches(root, g):
            add(p, at[0], "GLOB_NO_MATCH", f"`{g}` matches no file in {root}.", "warning")


def lint_sentences(p: Path, lines, add) -> None:
    """ASD-STE100: WORDS words or fewer in each sentence of the prose. Code, tables and globs do not count."""
    for n, line, fenced in lines:
        t = line.strip()
        if fenced or not t or t.startswith(("|", "<!--", "Applies to:")):
            continue
        t = re.sub(r"^#+\s*(`[^`]+`:\s*)?|\s*\([A-Z]+\)$|^[-*]\s+|\*\*", "", t)
        for sentence in re.split(r"(?<=[.!?])\s+", t):
            k = len(re.findall(r"`[^`]*`|\S+", sentence))
            if k > WORDS:
                add(
                    p,
                    n,
                    "LONG_SENTENCE",
                    f"has a sentence of {k} words. Use {WORDS} words or fewer, and one idea in each sentence.",
                )


# --- index: "## How to Use", "## Topics" and "## Quick Reference" of SKILL.md, made from the references

USE_HEAD = "Read the reference of each topic that your task touches, for example:"
USE_EXAMPLES = 3  # How to Use names the first references only. The Topics table links each one
USE_TAIL = [
    "Each reference contains:",
    "- An `Applies to` line with the files and the tasks of the topic",
    "- An index table with the ID, the impact and the text of each rule",
    "- One section for each rule: what goes wrong, an incorrect example and a correct example",
    "- A `## Reference` list of the official docs pages, if a rule uses one",
]
ACRONYMS = {"api", "cli", "ui", "ux", "seo", "i18n", "a11y", "ipc", "ota", "ci", "cd", "sql", "orm"}


def topic_title(stem: str) -> str:
    """The name of a topic from its file name: api-standards -> API standards."""
    words = [w.upper() if w in ACRONYMS else w for w in stem.split("-")]
    return " ".join(words)[:1].upper() + " ".join(words)[1:]


def table_order(text: str) -> dict[str, int]:
    """topic -> its row in the present Topics table. A person can change the order of topics with the same impact."""
    m = re.search(r"^## Topics[ \t]*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    out: dict[str, int] = {}
    for k, line in enumerate(x for x in (m.group(1) if m else "").splitlines() if x.startswith("|")):
        for path in re.findall(r"references/(?:[\w-]+/)?([\w.-]+)\.md", line):
            out.setdefault(path, k)
    return out


@dataclass
class Ref:
    path: str  # references/<topic>.md or references/<area>/<topic>.md
    topic: str
    area: str  # "" for each area
    title: str
    applies: str | None
    rules: list  # (id, impact, rule) from the index table


def parse_ref(folder: Path, p: Path) -> Ref:
    lines = body_lines(read(p))
    at = next((i for i, (_, line, f) in enumerate(lines) if not f and line.startswith("# ")), None)
    applies = next(
        (line.split(":", 1)[1].strip() for _, line, f in lines if not f and line.startswith("Applies to:")), None
    )
    rows = table_at(lines, at or 0)
    rules = (
        [(c[0].strip("`"), c[1], c[2]) for _, c in rows[1:] if len(c) == 3]
        if rows and [c.lower() for c in rows[0][1]] == ["id", "impact", "rule"]
        else []
    )
    return Ref(
        p.relative_to(folder).as_posix(),
        p.stem,
        p.parent.name if p.parent.name != "references" else "",
        lines[at][1][2:].strip() if at is not None else p.stem,
        applies,
        rules,
    )


def level(refs: list[Ref]) -> int:
    """The highest impact of the rules, as an index of IMPACT. len(IMPACT) if no rule has a valid impact."""
    return min((IMPACT.index(r[1]) for x in refs for r in x.rules if r[1] in IMPACT), default=len(IMPACT))


def render_index(folder: Path) -> str:
    """The topics from the highest impact to the lowest. A topic with area files gets one "####" part for each area."""
    groups: dict[str, list[Ref]] = {}
    seen = table_order(read(folder / "SKILL.md"))
    for p in reference_files(folder):
        r = parse_ref(folder, p)
        groups.setdefault(r.topic, []).append(r)

    def order(
        item,
    ):  # the impact, then the present row, then the name. A new topic comes after the topics of its impact
        return level(item[1]), seen.get(item[0], len(seen) + 1), item[0]

    name = lambda lv: IMPACT[lv] if lv < len(IMPACT) else "-"
    table = ["| Priority | Topic | Impact | Prefix | Reference |", "|---|---|---|---|---|"]
    quick, paths = ["## Quick Reference"], []
    for k, (topic, refs) in enumerate(sorted(groups.items(), key=order), 1):
        refs.sort(key=lambda x: (x.area != "", x.area))
        paths += [x.path for x in refs]
        title = topic_title(topic)
        prefixes = (
            ", ".join(f"`{'-'.join(x.rules[0][0].split('-')[: 2 if x.area else 1])}-`" for x in refs if x.rules) or "-"
        )
        links = ", ".join(f"[{(x.area or 'all') if len(refs) > 1 else topic}]({x.path})" for x in refs)
        table.append(f"| {k} | {title} | {name(level(refs))} | {prefixes} | {links} |")
        quick += ["", f"### {title} ({name(level(refs))})"]
        for x in refs:
            if len(refs) > 1:
                quick += ["", f"#### {x.area.capitalize() if x.area else 'All areas'} ({name(level([x]))})"]
            quick += ["", f"Applies to: {x.applies or '?'}", ""] + [f"- `{rid}` - {rule}" for rid, _, rule in x.rules]
    use = ["## How to Use", "", USE_HEAD, "", "```", *paths[:USE_EXAMPLES], "```", "", *USE_TAIL]
    return "\n".join([*use, "", "## Topics", "", *table, "", *quick]) + "\n"


def old_topic_rows(text: str) -> dict[str, str]:
    """reference path -> "Applies to" text, from a Topics table of the form before 2026-12-17."""
    lines = body_lines(text)
    at = next((i for i, (_, line, f) in enumerate(lines) if not f and line.strip() == "## Topics"), None)
    rows = table_at(lines, at) if at is not None else []
    if not rows or [c.lower() for c in rows[0][1]] != OLD_TOPIC_HEAD:
        return {}
    out = {}
    for _, cells in rows[1:]:
        if len(cells) == 4:
            touch, task = cells[1], cells[2]
            out[cells[3].strip("`")] = (
                ", or when you ".join(x for x in (touch, task) if x) if touch else (f"when you {task}" if task else "")
            )
    return out


def quick_applies(text: str) -> dict[str, str]:
    """rule ID -> "Applies to" text, from a Quick Reference that a person wrote."""
    out, current, inside = {}, None, False
    for _, line, f in body_lines(text):
        if f:
            continue
        if line.startswith("#"):  # each heading starts a new part, with its own line
            inside, current = inside if line.startswith("###") else line.strip() == "## Quick Reference", None
        elif inside and line.startswith("Applies to:"):
            current = line.split(":", 1)[1].strip()
        elif inside and current and (m := re.match(r"- `([^`]+)`", line)):
            out[m.group(1)] = current
    return out


def write_index(folder: Path) -> list[str]:
    """Write the index at the end of SKILL.md. A reference with no "Applies to" line gets the line from an old Topics
    table. Returns the references that changed."""
    skill = folder / "SKILL.md"
    if not skill.is_file():
        raise Stop(f"{folder} has no SKILL.md.")
    text, changed = read(skill), []
    old, quick = old_topic_rows(text), quick_applies(text)
    for p in reference_files(folder):
        r = parse_ref(folder, p)
        if r.applies is not None:
            continue
        t = read(p)
        m = re.search(r"^\|\s*ID\s*\|", t, re.MULTILINE)
        value = old.get(r.path) or next((quick[rid] for rid, _, _ in r.rules if rid in quick), None)
        if not value or not m:
            raise Stop(
                f'{r.path} has no "Applies to:" line. Add it between the title and the index table, then run index again.'
            )
        p.write_text(t[: m.start()] + f"Applies to: {value}\n\n" + t[m.start() :], encoding="utf-8")
        changed.append(r.path)
    m = re.search(r"^## How to Use[ \t]*$", text, re.MULTILINE) or re.search(r"^## Topics[ \t]*$", text, re.MULTILINE)
    head = text[: m.start()] if m else text
    head = re.sub(r"\n*Generated by spec-steering from commit \w+\.\s*$", "\n", head)
    skill.write_text(head.rstrip("\n") + "\n\n" + render_index(folder), encoding="utf-8")
    return changed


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
    ix = sub.add_parser("index", help="make How to Use, Topics and Quick Reference of SKILL.md from the references")
    ix.add_argument("skill_dir", type=Path)
    ix.add_argument("--write", action="store_true", help="replace the two sections at the end of SKILL.md")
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
                for x in write_index(a.skill_dir):
                    print(f"APPLIES {x}: the line comes from the old SKILL.md")
                print(f"WROTE {a.skill_dir / 'SKILL.md'}")
            else:
                print(render_index(a.skill_dir), end="")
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

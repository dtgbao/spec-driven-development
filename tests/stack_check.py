"""Check the libraries of tech-stack and the scanners of devsecops on their registries. The owner of the plugin runs this before a release.

Usage: python3 -B tests/stack_check.py [table ...]

STOP:  the library is archived, deprecated or discontinued, or it has no release and no commit in 18 months. Remove it.
ORDER: a later option of the row has more use than an earlier one. Sort the row again.
ERROR: the registry gave no answer. Run it again.
Then set the "Checked:" date of each table. The numbers are downloads (npm: week, PyPI and pub.dev: month, crates.io: 90 days,
NuGet: all) or GitHub stars. Two options are compared only if they are on the same registry.
"""

from __future__ import annotations

import itertools
import json
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
TABLES = SKILLS / "tech-stack/references"
SCANNERS = SKILLS / "devsecops/references/scanners.md"
OLD = timedelta(days=548)
# The name in the table: its registry and its ID. The first name that an option contains is its package.
PACKAGES: dict[str, dict[str, str]] = {
    "python": {
        "FastAPI": "pypi:fastapi",
        "Flask": "pypi:flask",
        "Django": "pypi:django",
        "Pydantic": "pypi:pydantic",
        "marshmallow": "pypi:marshmallow",
        "msgspec": "pypi:msgspec",
        "SQLAlchemy": "pypi:sqlalchemy",
        "SQLModel": "pypi:sqlmodel",
        "Alembic": "pypi:alembic",
        "Aerich": "pypi:aerich",
        "Celery": "pypi:celery",
        "RQ": "pypi:rq",
        "Taskiq": "pypi:taskiq",
        "Temporal": "pypi:temporalio",
        "Prefect": "pypi:prefect",
        "Airflow": "pypi:apache-airflow",
        "confluent-kafka": "pypi:confluent-kafka",
        "kafka-python": "pypi:kafka-python",
        "aiokafka": "pypi:aiokafka",
        "tenacity": "pypi:tenacity",
        "stamina": "pypi:stamina",
        "dependency-injector": "pypi:dependency-injector",
        "dishka": "pypi:dishka",
        "pytest": "pypi:pytest",
        "Ruff": "pypi:ruff",
        "Flake8": "pypi:flake8",
        "Pylint": "pypi:pylint",
        "Black": "pypi:black",
        "mypy": "pypi:mypy",
        "ty": "pypi:ty",
        "Pyright": "pypi:pyright",
    },
    "react": {
        "Vite": "npm:vite",
        "Next.js": "npm:next",
        "TanStack Start": "npm:@tanstack/react-start",
        "React Router": "npm:react-router",
        "TanStack Router": "npm:@tanstack/react-router",
        "TanStack Query": "npm:@tanstack/react-query",
        "SWR": "npm:swr",
        "shadcn/ui": "npm:shadcn",
        "MUI": "npm:@mui/material",
        "Ant Design": "npm:antd",
        "Radix": "npm:@radix-ui/react-dialog",
        "Base UI": "npm:@base-ui/react",
        "Zustand": "npm:zustand",
        "Redux Toolkit": "npm:@reduxjs/toolkit",
        "Jotai": "npm:jotai",
        "React Hook Form": "npm:react-hook-form",
        "TanStack Form": "npm:@tanstack/react-form",
        "Formik": "npm:formik",
        "Zod": "npm:zod",
        "Valibot": "npm:valibot",
        "Yup": "npm:yup",
        "usehooks-ts": "npm:usehooks-ts",
        "react-use": "npm:react-use",
        "ahooks": "npm:ahooks",
        "Vitest": "npm:vitest",
        "Jest": "npm:jest",
        "Playwright": "npm:@playwright/test",
        "Cypress": "npm:cypress",
        "ESLint": "npm:eslint",
        "Oxlint": "npm:oxlint",
        "Biome": "npm:@biomejs/biome",
        "Prettier": "npm:prettier",
        "Oxfmt": "npm:oxfmt",
        "TypeScript": "npm:typescript",
    },
    "apple": {
        "Composable Architecture": "gh:pointfreeco/swift-composable-architecture",
        "Alamofire": "gh:Alamofire/Alamofire",
        "OpenAPI Generator": "gh:apple/swift-openapi-generator",
        "GRDB": "gh:groue/GRDB.swift",
        "Valet": "gh:square/Valet",
        "Swinject": "gh:Swinject/Swinject",
        "Factory": "gh:hmlongco/Factory",
        "Kingfisher": "gh:onevcat/Kingfisher",
        "Nuke": "gh:kean/Nuke",
        "Sparkle": "gh:sparkle-project/Sparkle",
        "Snapshot Testing": "gh:pointfreeco/swift-snapshot-testing",
        "SwiftLint": "gh:realm/SwiftLint",
        "SwiftFormat": "gh:nicklockwood/SwiftFormat",
        "swift-format": "gh:swiftlang/swift-format",
    },
    "android": {
        "Decompose": "gh:arkivanov/Decompose",
        "Circuit": "gh:slackhq/circuit",
        "Voyager": "gh:adrielcafe/voyager",
        "Retrofit": "gh:square/retrofit",
        "Ktor": "gh:ktorio/ktor",
        "Apollo": "gh:apollographql/apollo-kotlin",
        "SQLDelight": "gh:sqldelight/sqldelight",
        "ObjectBox": "gh:objectbox/objectbox-java",
        "Tink": "gh:tink-crypto/tink-java",
        "Hilt": "gh:google/dagger",
        "Koin": "gh:InsertKoinIO/koin",
        "Metro": "gh:ZacSweers/metro",
        "Glide": "gh:bumptech/glide",
        "Coil": "gh:coil-kt/coil",
        "Mockito": "gh:mockito/mockito",
        "MockK": "gh:mockk/mockk",
        "detekt": "gh:detekt/detekt",
        "ktlint": "gh:pinterest/ktlint",
        "ktfmt": "gh:facebook/ktfmt",
    },
    "flutter": {
        "Riverpod": "pub:flutter_riverpod",
        "Bloc": "pub:flutter_bloc",
        "provider": "pub:provider",
        "go_router": "pub:go_router",
        "auto_route": "pub:auto_route",
        "retrofit": "pub:retrofit",
        "dio": "pub:dio",
        "http": "pub:http",
        "sqflite": "pub:sqflite",
        "drift": "pub:drift",
        "hive_ce": "pub:hive_ce",
        "shared_preferences": "pub:shared_preferences",
        "json_serializable": "pub:json_serializable",
        "freezed": "pub:freezed",
        "get_it": "pub:get_it",
        "flutter_secure_storage": "pub:flutter_secure_storage",
        "cached_network_image": "pub:cached_network_image",
        "workmanager": "pub:workmanager",
        "background_fetch": "pub:background_fetch",
        "mocktail": "pub:mocktail",
        "mockito": "pub:mockito",
        "Patrol": "pub:patrol",
        "flutter_lints": "pub:flutter_lints",
        "very_good_analysis": "pub:very_good_analysis",
    },
    "react-native": {
        "Expo Router": "npm:expo-router",
        "Expo UI": "npm:@expo/ui",
        "Expo": "npm:expo",
        "React Navigation": "npm:@react-navigation/native",
        "React Native Paper": "npm:react-native-paper",
        "HeroUI Native": "npm:heroui-native",
        "NativeWind": "npm:nativewind",
        "Unistyles": "npm:react-native-unistyles",
        "expo-sqlite": "npm:expo-sqlite",
        "WatermelonDB": "npm:@nozbe/watermelondb",
        "AsyncStorage": "npm:@react-native-async-storage/async-storage",
        "MMKV": "npm:react-native-mmkv",
        "expo-secure-store": "npm:expo-secure-store",
        "react-native-keychain": "npm:react-native-keychain",
        "FlashList": "npm:@shopify/flash-list",
        "Legend List": "npm:@legendapp/list",
        "expo-background-task": "npm:expo-background-task",
        "react-native-background-fetch": "npm:react-native-background-fetch",
        "Testing Library": "npm:@testing-library/react-native",
        "Maestro": "gh:mobile-dev-inc/maestro",
        "Detox": "gh:wix/Detox",
    },
    "electron": {
        "electron-vite": "npm:electron-vite",
        "vite-plugin-electron": "npm:vite-plugin-electron",
        "Electron Forge with its Vite plugin": "npm:@electron-forge/plugin-vite",
        "Electron Forge": "npm:@electron-forge/cli",
        "electron-updater": "npm:electron-updater",
        "update-electron-app": "npm:update-electron-app",
        "electron-builder": "npm:electron-builder",
        "better-sqlite3": "npm:better-sqlite3",
        "sqlite3": "npm:sqlite3",
        "Drizzle": "npm:drizzle-orm",
        "Prisma": "npm:@prisma/client",
        "lowdb": "npm:lowdb",
        "electron-store": "npm:electron-store",
        "Playwright": "npm:@playwright/test",
        "WebdriverIO": "npm:webdriverio",
    },
    "tauri": {
        "ts-rs": "crate:ts-rs",
        "Specta": "crate:specta",
        "rusqlite": "crate:rusqlite",
        "sqlx": "crate:sqlx",
        "Diesel": "crate:diesel",
        "Store plugin": "npm:@tauri-apps/plugin-store",
        "keyring": "crate:keyring",
        "Stronghold": "crate:tauri-plugin-stronghold",
        "Updater plugin": "npm:@tauri-apps/plugin-updater",
        "WebdriverIO": "npm:webdriverio",
    },
    "windows": {
        "Avalonia": "nuget:Avalonia",
        "WinUI": "nuget:Microsoft.WindowsAppSDK",
        "CommunityToolkit.Mvvm": "nuget:CommunityToolkit.Mvvm",
        "Prism": "nuget:Prism.Core",
        "ReactiveUI": "nuget:ReactiveUI",
        "Dapper": "nuget:Dapper",
        "EF Core": "nuget:Microsoft.EntityFrameworkCore.Sqlite",
        "sqlite-net": "nuget:sqlite-net-pcl",
        "Microsoft.Extensions.DependencyInjection": "nuget:Microsoft.Extensions.DependencyInjection",
        "Autofac": "nuget:Autofac",
        "HttpClient": "nuget:Microsoft.Extensions.Http.Resilience",
        "Refit": "nuget:Refit",
        "Velopack": "nuget:Velopack",
        "AutoUpdater.NET": "nuget:Autoupdater.NET.Official",
        "xUnit": "nuget:xunit",
        "NUnit": "nuget:NUnit",
        "MSTest": "nuget:MSTest.TestFramework",
        "SonarAnalyzer": "nuget:SonarAnalyzer.CSharp",
        "Roslynator": "nuget:Roslynator.Analyzers",
        "CSharpier": "nuget:CSharpier",
    },
    "infrastructure": {
        "Terraform": "gh:hashicorp/terraform",
        "OpenTofu": "gh:opentofu/opentofu",
        "Pulumi": "gh:pulumi/pulumi",
        "SST": "gh:anomalyco/sst",
        "Encore": "gh:encoredev/encore",
        "Nitric": "gh:nitrictech/nitric",
        "Jenkins": "gh:jenkinsci/jenkins",
        "k6": "gh:grafana/k6",
        "Locust": "gh:locustio/locust",
        "JMeter": "gh:apache/jmeter",
    },
    "scanners": {
        "Betterleaks": "gh:betterleaks/betterleaks",
        "Gitleaks": "gh:gitleaks/gitleaks",
        "TruffleHog": "gh:trufflesecurity/trufflehog",
        "Opengrep": "gh:opengrep/opengrep",
        "Semgrep": "gh:semgrep/semgrep",
        "CodeQL": "gh:github/codeql",
        "Trivy": "gh:aquasecurity/trivy",
        "Grype": "gh:anchore/grype",
        "OSV-Scanner": "gh:google/osv-scanner",
        "Checkov": "gh:bridgecrewio/checkov",
        "Renovate": "gh:renovatebot/renovate",
        "Dependabot": "gh:dependabot/dependabot-core",
        "zizmor": "gh:zizmorcore/zizmor",
        "actionlint": "gh:rhysd/actionlint",
        "Nuclei": "gh:projectdiscovery/nuclei",
        "ZAP": "gh:zaproxy/zaproxy",
    },
}
# Parts with no package of their own: a part of the platform or the framework, a server, or a package of the framework.
PLATFORM = [
    "PostgreSQL",
    "SQLite",
    "Redis",
    "RabbitMQ",
    "SQS",
    "`Depends`",
    "Django ORM",
    "Django migrations",
    "UI SDK",
    "SwiftUI",
    "UIKit",
    "`@Observable`",
    "NavigationStack",
    "URLSession",
    "SwiftData",
    "Core Data",
    "Keychain",
    "Initializers",
    "AsyncImage",
    "BackgroundTasks",
    "App Store",
    "Swift Testing",
    "XCTest",
    "XCUITest",
    "Compose",
    "Views",
    "ViewModel",
    "Navigation 3",
    "Navigation Compose",
    "Room",
    "DataStore",
    "Android Keystore",
    "WorkManager",
    "foreground service",
    "JUnit",
    "Material",
    "Cupertino",
    "React Native with no framework",
    "contextBridge",
    "safeStorage",
    "Tauri commands",
    "WPF",
    "Credential Locker",
    "DPAPI",
    "Microsoft Store",
    "Android Lint",
    "`dart format`",
    "Clippy",
    "rustfmt",
    ".NET analyzers",
    "`dotnet format`",
    "GitHub Actions",
    "GitLab CI",
]


def path(table: str) -> Path:
    return SCANNERS if table == "scanners" else TABLES / f"{table}.md"


def rows(table: str) -> list[tuple[str, list[str]]]:
    """The rows of the first table of a file: (the need, its options)."""
    text = path(table).read_text(encoding="utf-8").split("|---|---|\n")[1].split("\n\n")[0]
    lines = [l for l in text.splitlines() if l.startswith("| ")]
    cells = [[c.strip() for c in l.strip("| ").split(" | ")] for l in lines]
    return [(need, options.split(" · ")) for need, options in cells]


def package(table: str, option: str) -> str | None:
    """The registry ID of an option. The note in parentheses does not count."""
    name = re.sub(r"\(.*?\)", "", option)
    if any(p in name for p in ("Django ORM", "Django migrations")):
        return None
    return next((i for n, i in PACKAGES[table].items() if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", name)), None)


def get(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "stack-check"})
    for wait in (2, 5, 10, 20, 0):
        try:
            with urllib.request.urlopen(request, timeout=25) as r:
                return json.load(r)
        except OSError:  # often the limit of the registry
            if not wait:
                raise
            time.sleep(wait)
    raise AssertionError


def github(repo: str) -> dict:
    out = subprocess.run(["gh", "api", f"repos/{repo}"], capture_output=True, text=True, check=False)
    if out.returncode:
        raise OSError(f"gh api repos/{repo}: {out.stderr.strip()[:100]}")
    return json.loads(out.stdout)


NPM = "https://api.npmjs.org/downloads/point/last-week/"
npm_use: dict[str, int] = {}


def load_npm_use(names: list[str]) -> None:
    """One call for all names with no scope: npm limits the calls. It has no such call for a name with a scope."""
    if len(names) > 1:
        npm_use.update({k: v["downloads"] for k, v in get(NPM + ",".join(names)).items() if v})


def look_up(ident: str) -> tuple[int, str, str, str]:
    """The use, the date of the last release, the reason to stop, and the text with the repository."""
    kind, name = ident.split(":", 1)
    if kind == "gh":
        d = github(name)
        return d["stargazers_count"], d["pushed_at"], "archived" if d["archived"] else "", ""
    if kind == "npm":
        d = get("https://registry.npmjs.org/" + name.replace("/", "%2f"))
        latest = d["dist-tags"]["latest"]
        use = npm_use.get(name) or get(NPM + name)["downloads"]
        stop = "deprecated" if d["versions"][latest].get("deprecated") else ""
        return use, d["time"][latest], stop, json.dumps(d.get("repository", ""))
    if kind == "pypi":
        d = get(f"https://pypi.org/pypi/{name}/json")
        use = get(f"https://pypistats.org/api/packages/{name}/recent")["data"]["last_month"]
        return use, d["urls"][0]["upload_time_iso_8601"], "", json.dumps(d["info"].get("project_urls") or "")
    if kind == "pub":
        d = get(f"https://pub.dev/api/packages/{name}")
        use = get(f"https://pub.dev/api/packages/{name}/score")["downloadCount30Days"]
        stop = "discontinued" if d.get("isDiscontinued") else ""
        return use, d["latest"]["published"], stop, json.dumps(d["latest"]["pubspec"])
    if kind == "crate":
        d = get(f"https://crates.io/api/v1/crates/{name}")["crate"]
        return d["recent_downloads"], d["updated_at"], "", d.get("repository") or ""
    found = get(f"https://azuresearch-usnc.nuget.org/query?q=packageid:{name}&prerelease=false")["data"][0]
    pages = get(f"https://api.nuget.org/v3/registration5-semver1/{name.lower()}/index.json")["items"]
    return found["totalDownloads"], pages[-1]["commitTimeStamp"], "", found.get("projectUrl") or ""


def check(ident: str) -> tuple[int | None, str]:
    """The use of a package, and the text of its problem."""
    try:
        use, date, stop, text = look_up(ident)
        limit = (datetime.now(UTC) - OLD).date().isoformat()
        if not stop and date[:10] < limit:
            stop = f"no release since {date[:10]}"
            repo = re.search(r"github\.com[/:]([\w.-]+/[\w.-]+?)(?:\.git)?(?=[/\"#]|$)", text)
            if repo:
                d = github(repo[1])
                if not d["archived"] and d["pushed_at"][:10] >= limit:
                    stop = ""
        return use, f"STOP  {ident}: {stop}" if stop else ""
    except (OSError, KeyError, IndexError, ValueError) as e:
        return None, f"ERROR {ident}: {type(e).__name__} {str(e)[:100]}"


def order(table: str, use: dict[str, int | None]) -> list[str]:
    out = []
    for need, options in rows(table):
        ids = [i for o in options if (i := package(table, o)) and use.get(i)]
        for a, b in itertools.pairwise(ids):
            if a.split(":")[0] == b.split(":")[0] and (use[b] or 0) > (use[a] or 0):
                out.append(f"ORDER {table}, {need}: {b} {use[b]:,} is after {a} {use[a]:,}")
    return out


def main() -> int:
    tables = sys.argv[1:] or list(PACKAGES)
    if unknown := [t for t in tables if t not in PACKAGES]:
        print(f"no table: {', '.join(unknown)}\n{__doc__}", file=sys.stderr)
        return 2
    by_kind: dict[str, list[str]] = {}
    for ident in dict.fromkeys(i for t in tables for i in PACKAGES[t].values()):
        by_kind.setdefault(ident.split(":")[0], []).append(ident)
    load_npm_use([i[4:] for i in by_kind.get("npm", []) if "@" not in i])
    use: dict[str, int | None] = {}
    problems = []
    with ThreadPoolExecutor(
        len(by_kind)
    ) as kinds:  # each registry has its own few workers, because it limits the calls

        def run(ids: list[str]) -> list[tuple[str, tuple[int | None, str]]]:
            with ThreadPoolExecutor(3) as pool:
                return list(zip(ids, pool.map(check, ids)))

        for found in kinds.map(run, by_kind.values()):
            for ident, (n, problem) in found:
                use[ident] = n
                problems += [problem] * bool(problem)
    problems += [p for t in tables for p in order(t, use)]
    print("\n".join(problems + [f"packages={len(use)} problems={len(problems)}"]))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

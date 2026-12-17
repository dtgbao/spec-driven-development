# Topics

`steering.py detect` reads this file. Each `##` heading is a project type, and each row is one topic. The first column is the file name in `references/`, or in `references/<area>/` when the topic splits by area. The prefix starts each rule ID in that file.

Cover a topic only if a guide, a skill, the code, its history or the user gives a rule. A topic with no rule gets no file.

A rule that a linter, a type checker or a formatter can check is mechanical. It is a lint proposal for the report, not a rule. Examples: Ruff `G004` for log calls, `vue/component-api-style`, commitlint for commit messages, pinact for pinned actions.

The `Evidence` column names the sources. The globs of the topic go into the `Applies to` line of its reference.

## all

| Topic | Prefix | Cover | Evidence |
|---|---|---|---|
| code-conventions | code | Names, file layout, import order, module limits, comments | Formatter and linter configs, the 3 newest modules, review comments in `git log` |
| testing-standards | test | Test layout, test sizes, fixtures, test doubles, coverage limit, the command of each suite | Test folders, test configs, CI test steps, the newest test files |
| security-policies | sec | Authentication, authorization, input checks, secrets, dependency audit | Auth modules, middleware, `.env.example`, CI audit steps, `SECURITY.md` |
| error-handling | err | Error types, error messages, retries, what to log at each level | Error classes, the global error handler, logger setup |
| dependencies | dep | How to add a package, version pins, the lock file, packages that the team refused | Manifests, lock files, `git log` of the manifests, Renovate or Dependabot configs |
| git-workflow | git | Branch names, commit messages, pull request size, review, merge method | `CONTRIBUTING.md`, PR templates, commitlint, `git log --oneline -50` |
| deployment-workflow | deploy | Build, environments, release steps, rollback, CI/CD stages | CI files, `Dockerfile`, infrastructure files, release scripts |

## backend

| Topic | Prefix | Cover | Evidence |
|---|---|---|---|
| api-standards | api | Route names, request and response form, error body, status codes, versions, pagination | Route modules, OpenAPI or GraphQL schemas, API tests |
| data-access | data | Schema rules, migrations, transactions, queries, the ORM limits | Models, migration folder, repository modules |
| background-jobs | job | Queues, retries, idempotency, schedules | Worker modules, queue configs, cron files |
| configuration | config | Settings sources, environment variables, feature flags | Settings modules, `.env.example`, deploy configs |
| observability | obs | Log format, metrics, traces, health checks | Logger and tracer setup, dashboards in the repository |

## frontend

| Topic | Prefix | Cover | Evidence |
|---|---|---|---|
| components | comp | Component layout, props, composition, file names | Component folders, the design system package, Storybook |
| state-management | state | Local state, shared state, server data and its cache | Store modules, query clients, hooks |
| styling | style | Design tokens, CSS method, themes, responsive layout | Theme files, CSS configs, token files |
| accessibility | a11y | Semantic HTML, labels, keyboard use, contrast, a11y tests | a11y lint rules, a11y tests, form components |
| forms-validation | form | Form library, validation schemas, error display | Form components, schema modules |
| i18n | i18n | Message files, keys, plurals, dates and numbers | Locale folders, i18n setup |
| frontend-performance | perf | Bundle size, lazy load, render cost, images | Bundler config, size limits in CI, image components |

## web

Use the `frontend` topics too.

| Topic | Prefix | Cover | Evidence |
|---|---|---|---|
| rendering | render | Server and client boundaries, static and dynamic pages, cache | Framework config, page and layout files |
| routing | route | Route layout, links, redirects, middleware | Route folders, middleware files |
| seo | seo | Metadata, sitemaps, structured data | Metadata modules, sitemap and robots files |

## desktop

| Topic | Prefix | Cover | Evidence |
|---|---|---|---|
| process-model | proc | Main and renderer processes, IPC channels, the preload bridge | Main entry, preload scripts, IPC modules |
| native-integration | native | File system, OS APIs, menus, tray, notifications | Native modules, permission configs |
| packaging-release | pack | Installers, code signing, notarization, auto-update | Builder configs, release CI, update server config |
| cross-platform | xplat | Path rules, the differences of each OS, the test matrix | Platform checks in the code, the CI OS matrix |

## mobile

| Topic | Prefix | Cover | Evidence |
|---|---|---|---|
| navigation | nav | Screen layout, stacks and tabs, deep links | Navigator modules, link configs |
| offline-storage | store | Local database, sync, conflict rules | Storage modules, sync services |
| platform-guidelines | platform | Human Interface Guidelines, Material, permissions, platform code | Platform folders, permission manifests |
| mobile-release | release | Store builds, version numbers, signing, OTA updates | Fastlane, EAS or Gradle configs, release CI |
| mobile-performance | mperf | Startup time, long lists, images, battery | Profiling notes, list components |

## library

| Topic | Prefix | Cover | Evidence |
|---|---|---|---|
| public-api | pub | Exported names, semantic versions, deprecation, changelog | Package entry, `CHANGELOG.md`, release tags |
| cli-ux | cli | Commands, flags, output form, exit codes, help text | CLI entry module, CLI tests |

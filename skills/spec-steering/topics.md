# Topics

`steering.py detect` reads this file. Each `##` heading is a project type, and each row is one topic. The first column is the folder name in `rules/`.

Cover a topic only if a guide, a skill, the code, its history, the docs or the user gives a rule that the filter keeps (`SKILL.md`, section 3). A topic with no rule gets no folder. The `Cover` column says where to look. Most of what you find there is for a tool or a test, and not for a rule.

The `Evidence` column names the sources. The globs of the topic go into its area lines in `rules/_topics.md`.

## all

| Topic | Cover | Evidence |
|---|---|---|
| code-conventions | Names, file layout, import order, module limits, comments | Formatter and linter configs, the 3 newest modules, review comments in `git log` |
| testing-standards | Test layout, test sizes, fixtures, test doubles, coverage limit, the command of each suite | Test folders, test configs, CI test steps, the newest test files |
| security-policies | Authentication, authorization, input checks, secrets, dependency audit | Auth modules, middleware, `.env.example`, CI audit steps, `SECURITY.md` |
| error-handling | Error types, error messages, retries, what to log at each level | Error classes, the global error handler, logger setup |
| dependencies | How to add a package, version pins, the lock file, packages that the team refused | Manifests, lock files, `git log` of the manifests, Renovate or Dependabot configs |
| git-workflow | Branch names, commit messages, pull request size, review, merge method | `CONTRIBUTING.md`, PR templates, commitlint, `git log --oneline -50` |
| deployment-workflow | Build, environments, release steps, rollback, CI/CD stages | CI files, `Dockerfile`, infrastructure files, release scripts |

## backend

| Topic | Cover | Evidence |
|---|---|---|
| api-standards | Route names, request and response form, error body, status codes, versions, pagination | Route modules, OpenAPI or GraphQL schemas, API tests |
| data-access | Schema rules, migrations, transactions, queries, the ORM limits | Models, migration folder, repository modules |
| background-jobs | Queues, retries, idempotency, schedules | Worker modules, queue configs, cron files |
| configuration | Settings sources, environment variables, feature flags | Settings modules, `.env.example`, deploy configs |
| observability | Log format, metrics, traces, health checks | Logger and tracer setup, dashboards in the repository |

## frontend

| Topic | Cover | Evidence |
|---|---|---|
| components | Component layout, props, composition, file names | Component folders, the design system package, Storybook |
| state-management | Local state, shared state, server data and its cache | Store modules, query clients, hooks |
| styling | Design tokens, CSS method, themes, responsive layout | Theme files, CSS configs, token files |
| accessibility | Semantic HTML, labels, keyboard use, contrast, a11y tests | a11y lint rules, a11y tests, form components |
| forms-validation | Form library, validation schemas, error display | Form components, schema modules |
| i18n | Message files, keys, plurals, dates and numbers | Locale folders, i18n setup |
| frontend-performance | Bundle size, lazy load, render cost, images | Bundler config, size limits in CI, image components |

## web

Use the `frontend` topics too.

| Topic | Cover | Evidence |
|---|---|---|
| rendering | Server and client boundaries, static and dynamic pages, cache | Framework config, page and layout files |
| routing | Route layout, links, redirects, middleware | Route folders, middleware files |
| seo | Metadata, sitemaps, structured data | Metadata modules, sitemap and robots files |

## desktop

| Topic | Cover | Evidence |
|---|---|---|
| process-model | Main and renderer processes, IPC channels, the preload bridge | Main entry, preload scripts, IPC modules |
| native-integration | File system, OS APIs, menus, tray, notifications | Native modules, permission configs |
| packaging-release | Installers, code signing, notarization, auto-update | Builder configs, release CI, update server config |
| cross-platform | Path rules, the differences of each OS, the test matrix | Platform checks in the code, the CI OS matrix |

## mobile

| Topic | Cover | Evidence |
|---|---|---|
| navigation | Screen layout, stacks and tabs, deep links | Navigator modules, link configs |
| offline-storage | Local database, sync, conflict rules | Storage modules, sync services |
| platform-guidelines | Human Interface Guidelines, Material, permissions, platform code | Platform folders, permission manifests |
| mobile-release | Store builds, version numbers, signing, OTA updates | Fastlane, EAS or Gradle configs, release CI |
| mobile-performance | Startup time, long lists, images, battery | Profiling notes, list components |

## library

| Topic | Cover | Evidence |
|---|---|---|
| public-api | Exported names, semantic versions, deprecation, changelog | Package entry, `CHANGELOG.md`, release tags |
| cli-ux | Commands, flags, output form, exit codes, help text | CLI entry module, CLI tests |

# Merge checks

A merge check is a command that stops the merge if it fails. If a check cannot fail, or if it depends on luck, nobody looks at it.

| Check | When |
|---|---|
| Format, lint, types | Each change, in seconds. Also in the hook before a commit |
| Tests, and the build of the file that you release | Each change |
| Tests with a database or another service | Each change, with the service in the job |
| End-to-end tests | The main flows on each change. All others each night |
| Scans | See `scanners.md` |

Take only the checks that the repository has a command for. A missing one is a decision of the user.

## Run the command of the developers, and let it fail

A pipeline with its own commands gives other results than the computer of a developer. A check after the merge finds the fault too late.

**Incorrect (after the merge, with its own command, and the result does not count):**

```yaml
name: checks
on:
  push:
    branches: [main]
permissions: {}
jobs:
  checks:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: npx eslint src || true
      - run: npx vitest run
        continue-on-error: true
```

**Correct (before the merge, the same scripts, side by side, and only for the newest commit):**

```yaml
name: checks
on: pull_request
permissions: {}
concurrency:
  group: checks-${{ github.ref }}
  cancel-in-progress: true
jobs:
  lint:
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: ./lint.sh
  test:
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: ./test.sh
```

`./lint.sh` and `./test.sh` stand for the commands in the README, the manifest or the task file of the repository.

**Prove it:** open a pull request with one lint error, and then one with a wrong test. Each time, its job is red.

Reference: [GitHub: Control workflow concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)

## Require one check that always answers

A path filter skips the full workflow. Then its required check waits forever, and the merge is blocked. A skipped job is the opposite: it counts as passed. This is also true if it was skipped because another job failed. Then a bad change can merge.

**Incorrect (a change of the docs cannot merge if `test` is required):**

```yaml
name: checks
on:
  pull_request:
    paths: [src/**]
permissions: {}
jobs:
  test:
    runs-on: ubuntu-24.04
    steps:
      - run: ./test.sh
```

**Correct (the user requires only `merge`, and it fails if one job failed or stopped):**

```yaml
name: checks
on: pull_request
permissions: {}
jobs:
  changes:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    outputs:
      code: ${{ steps.diff.outputs.code }}
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
          fetch-depth: 2
      - id: diff
        run: |
          code=true
          if git diff --quiet HEAD^1 HEAD -- . ':!docs'; then code=false; fi
          echo "code=$code" >> "$GITHUB_OUTPUT"
  test:
    needs: changes
    if: needs.changes.outputs.code == 'true'
    runs-on: ubuntu-24.04
    steps:
      - run: ./test.sh
  merge:
    needs: [changes, test]
    if: always()
    runs-on: ubuntu-24.04
    steps:
      - run: exit 1
        if: contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled')
```

Exclude only the folders that no check reads. Then a new folder starts the tests.

**Prove it:** a pull request that changes only `docs/` can merge, and `test` is skipped. One with a wrong test cannot merge.

Reference: [GitHub: Handling skipped but required checks](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks#handling-skipped-but-required-checks)

## Start the database of a test with the job

A shared test database keeps the data of other runs. A pull request from a fork gets no secret. So a password from the secrets is empty there, and the job fails.

**Incorrect (one database for all runs, and no run for a fork):**

```yaml
jobs:
  test:
    runs-on: ubuntu-24.04
    steps:
      - run: ./test.sh
        env:
          DATABASE_URL: ${{ secrets.TEST_DATABASE_URL }}
```

**Correct (a new database for minutes, so its password protects nothing):**

```yaml
jobs:
  test:
    runs-on: ubuntu-24.04
    services:
      postgres:
        image: postgres:18.7@sha256:6ffe8a1f493d046f17c6ba72238347d9b9c63bf90d1dd385ecee394942eaf8bc
        env:
          POSTGRES_PASSWORD: test
        ports: ["127.0.0.1:5432:5432"]
        options: --health-cmd "pg_isready -U postgres" --health-interval 2s --health-retries 15
    steps:
      - run: ./test.sh
        env:
          DATABASE_URL: postgresql://postgres:test@127.0.0.1:5432/postgres
```

Use the version of the production. The job makes the tables with the migrations of the app. GitHub starts a service only on a Linux runner. On a macOS or Windows runner, a step of the job starts the database.

**Prove it:** a pull request from a fork passes the tests. Two runs at the same time do not disturb each other.

Reference: [GitHub: Creating PostgreSQL service containers](https://docs.github.com/en/actions/tutorials/use-containerized-services/create-postgresql-service-containers)

## Also

- Git does not have the ignored files, for example `.env` or test data. The job makes them from an example file, with no real secret. Else it tests something different.
- A test that fails only sometimes: correct it, or take it out of the merge check with an owner and an end date. Do not repeat it until it passes, and do not turn off a rule to get a green run.
- A failed job shows the name of the check, the file and the line. Save a report, a screenshot or a trace with `if: failure()`. Then a person or an agent can correct it from the log, for example with `gh run view --log-failed`. In a public repository, each person can read it.
- Too slow: measure each step first. Then, in this order: cache the downloads, run jobs side by side, skip what the change cannot break, divide the tests, move slow tests to the night, use a larger machine. Propose 10 minutes as the limit. The team can change it.
- Cache the downloads of the package manager, not the installed folder. The key is the hash of the lock file.
- With a merge queue, add the trigger `merge_group`. Else the required check never starts.

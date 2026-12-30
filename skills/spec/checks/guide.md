# Lint, format and type checks

One task adds the tools, their settings and the two hooks. The final task runs the checks one time.

## Which commands

Each check command exits with a code that is not 0 when it finds something. Run it from the root of the repository, for example `cd web && npx oxlint --deny-warnings`.

The table has examples. For a tool that it does not have, find the two commands in the official docs.

| Tool | Check command | Command for one file in a hook |
|---|---|---|
| Oxlint | `npx oxlint --deny-warnings` | `npx oxlint --deny-warnings` |
| ESLint | `npx eslint --max-warnings 0 .` | `npx eslint --max-warnings 0` |
| Biome | `npx biome ci .` | `npx biome lint`, `npx biome format --write` |
| Oxfmt | `npx oxfmt --check .` | `npx oxfmt` |
| Prettier | `npx prettier --check .` | `npx prettier --write` |
| TypeScript | `npx tsc --noEmit`, or `npx tsc -b` with project references | none |
| Ruff | `uv run ruff check`, `uv run ruff format --check` | `uv run ruff check`, `uv run ruff format` |
| ty, mypy, Pyright | `uv run ty check`, `uv run mypy .`, `uv run pyright` | none |
| detekt, ktlint | `./gradlew detekt lint`, `ktlint` | `ktlint`, `ktlint --format` |
| SwiftLint, swift-format | `swiftlint --strict`, `swift format lint --strict --recursive .` | `swiftlint --strict`, `swift format --in-place` |
| Dart | `flutter analyze`, `dart format --output=none --set-exit-if-changed .` | `dart analyze`, `dart format` |
| Clippy, rustfmt | `cargo clippy --all-targets -- -D warnings`, `cargo fmt --check` | `rustfmt` |
| CSharpier | `dotnet csharpier check .` | `dotnet csharpier format` |

Look at the help of the installed version before you write a command. Your memory is old.

## The level

- **New project:** the recommended rules, the rules for security and complexity, and strict types.
- **Existing project:** the recommended rules only. The settings change no old file, and the task corrects no old finding.
- Turn off each lint rule that conflicts with the formatter.
- Keep each tool at an exact version in the manifest, so that each person gets the same result.

## Hook before a commit

A hook tool that the repository has stays: add the jobs to it. Else use Lefthook. It runs format and lint on the staged files, the type check on the full project, and a scan for secrets. A repository with a scanner for secrets keeps it. It runs no tests and no check of the dependencies.

```yaml
# lefthook.yml
pre-commit:
  piped: true
  jobs:
    - name: format web
      root: web/
      glob: "*.{ts,tsx,js,jsx,css}"
      run: npx oxfmt {staged_files}
      stage_fixed: true
    - name: lint web
      root: web/
      glob: "*.{ts,tsx,js,jsx}"
      run: npx oxlint --deny-warnings {staged_files}
    - name: types web
      root: web/
      glob: "*.{ts,tsx}"
      run: npx tsc --noEmit
    - name: secrets
      run: >-
        bash -o pipefail -c 'git diff --cached --no-ext-diff --no-textconv --no-color
        --src-prefix=a/ --dst-prefix=b/ | betterleaks stdin --git-diff --redact --no-banner'
```

- The setup command of the README also runs `lefthook install`.
- In an existing project, the format job has only the folders that are already formatted. Name them in `glob` or `root`.

## Hook of the agent

After each edit, it formats and lints only the changed file, and gives the findings to the agent.

1. Copy `check_file.py` from the folder of this guide to `.agents/hooks/check_file.py`, with no change.
2. Write `.agents/hooks/checks.json`:

   ```json
   {"checks": [{"in": "web", "files": ["*.ts", "*.tsx"], "format": ["npx", "oxfmt"], "lint": ["npx", "oxlint", "--deny-warnings"]}]}
   ```

3. Connect it to the harness of this session, and to each other harness that the user named. Keep the hooks that the file has.

| Harness | File | Entry |
|---|---|---|
| Claude Code, Devin | `.claude/settings.json` | `{"hooks": {"PostToolUse": [{"matcher": "Edit\|Write\|Bash", "hooks": [{"type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.agents/hooks/check_file.py\"", "timeout": 60}]}]}}` |
| Codex | `.codex/hooks.json` | `{"hooks": {"PostToolUse": [{"matcher": "Edit\|Write", "hooks": [{"type": "command", "command": "python3 \"$(git rev-parse --show-toplevel)/.agents/hooks/check_file.py\"", "timeout": 60}]}]}}` |
| Copilot | `.github/hooks/check-file.json` | `{"version": 1, "hooks": {"PostToolUse": [{"type": "command", "matcher": "Edit\|Write", "command": "python3 .agents/hooks/check_file.py --copilot", "timeoutSec": 60}]}}` |

Codex runs a new hook only after the user trusts it with `/hooks`. Tell the user.

4. Prove the hook: write a file with one lint finding, and look for the finding in the output. Then delete the file.

## CI

If a CI file exists, the task adds the same check commands to it. If there is none, the task makes none, unless the request asks for it.

## Scans

Only for a yes to the offer `scans`. The answer names each scanner.

- The scanner of the code is one more command in `lint`.
- The scanner of the packages runs in the CI file, if there is one. Else it is a command of the README.
- CI also runs the scan for secrets, because a person can skip a hook.
- The scans find old problems at the first run. Report them, and correct none in this task.

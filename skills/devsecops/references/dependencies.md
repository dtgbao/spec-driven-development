# Dependencies

A package is code of a stranger with the rights of the app. On the computer of a developer and in CI, it can also run at the installation.

## Install exactly what the lock file has

A normal installation can select a newer version than the one that the tests used.

**Incorrect (can change the lock file in CI):**

```yaml
steps:
  - run: npm install
  - run: uv sync
```

**Correct (stops if the lock file and the manifest do not agree):**

```yaml
steps:
  - run: npm ci --ignore-scripts
  - run: uv sync --locked
```

Commit the lock file. Each package manager has such a command: find it in its docs. If a package needs its installation script, permit only that package by its name. For npm 11 or later, write it into `allowScripts` of `package.json` and run `npm ci --strict-allow-scripts`.

**Prove it:** change a version in the manifest and not in the lock file. The job fails.

Reference: [npm: npm ci](https://docs.npmjs.com/cli/commands/npm-ci)

## Wait some days before a routine update

Most stolen packages are found and removed after hours or days. An update on the first day gets them.

**Incorrect (each new version, as fast as possible, and no update for the actions):**

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: npm
    directory: /
    schedule:
      interval: daily
    cooldown:
      default-days: 1
```

**Correct (7 days for routine updates, one pull request for small ones):**

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: npm
    directory: /
    schedule:
      interval: weekly
    cooldown:
      default-days: 7
    groups:
      small:
        update-types: [minor, patch]
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
    cooldown:
      default-days: 7
```

The wait is not for security updates: Dependabot sends them immediately. Turn them on in the settings of the repository. The package manager can wait too, for example `exclude-newer = "7 days"` under `[tool.uv]`, or `min-release-age=7` in `.npmrc`.

**Prove it:** the page of Dependabot in the repository shows a run for each entry, and no error.

Reference: [GitHub: Dependabot options reference](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference)

## Also

- Before a new package: read its name again letter by letter, look at its repository, its age, its use and its last release. A name from a language model can be one that does not exist, or one that a stranger registered.
- Ten lines of your own code are often better than a package.
- A finding of a scanner is urgent if the app calls the weak function and a stranger can reach it. Else plan it.
- No fix exists: remove the package, turn off the function, or write down the risk with a date for the next look.
- Delete a package that nothing uses.

# Pipeline

A workflow is code that runs with rights. Review it as code of the app.

## Start each job with the right to read

The token of a job can write to the repository if the settings of the host permit it. Then one bad package of a test changes the code or a release.

**Incorrect (the settings of the host decide, and a push needs no right):**

```yaml
name: test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-24.04
    permissions: write-all
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - run: npm ci && npm test
```

**Correct (no right for the workflow, one right for the job, and no token in the folder):**

```yaml
name: test
on: [push, pull_request]
permissions: {}
jobs:
  test:
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: npm ci && npm test
```

**Prove it:** the log of the job shows `Contents: read` under "GITHUB_TOKEN Permissions", and nothing else that writes.

Reference: [GitHub: Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)

## Fix the commit of each outside action

A tag is a name that its owner can move. In March 2026, somebody moved 76 of the 77 tags of the Trivy action to code that stole secrets.

**Incorrect (tomorrow this tag can be other code):**

```yaml
name: test
on: pull_request
permissions: {}
jobs:
  test:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v7
        with:
          persist-credentials: false
      - run: npm ci && npm test
```

**Correct (the full commit, and the version for people):**

```yaml
name: test
on: pull_request
permissions: {}
jobs:
  test:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: npm ci && npm test
```

Take the commit from the repository of the action, never from memory: `gh api repos/actions/checkout/commits/v7.0.1 --jq .sha`. An action can load a tool itself: fix that version too. The tool for updates changes the commit and the comment together.

**Prove it:** `grep -rnE 'uses: [^#]+@' .github | grep -vE '@[0-9a-f]{40}'` finds only actions of this repository.

Reference: [GitHub: Using third-party actions](https://docs.github.com/en/actions/reference/security/secure-use#using-third-party-actions)

## Give text of a person to a script as a variable

The host puts `${{ … }}` into the script before the shell reads it. So the title of a pull request becomes a command.

**Incorrect (the title is a part of the script):**

```yaml
name: title
on: pull_request
permissions: {}
jobs:
  title:
    runs-on: ubuntu-24.04
    steps:
      - run: echo "${{ github.event.pull_request.title }}" | grep -E '^[A-Z]'
```

**Correct (the shell gets it as data):**

```yaml
name: title
on: pull_request
permissions: {}
jobs:
  title:
    runs-on: ubuntu-24.04
    steps:
      - run: printf '%s' "$TITLE" | grep -E '^[A-Z]'
        env:
          TITLE: ${{ github.event.pull_request.title }}
```

The name of a branch, the text of an issue, a commit message and an input of a start by hand are the same.

**Prove it:** open a pull request with the title `Test"; echo HACKED; "`. The log shows the title, and no line with only `HACKED`.

Reference: [GitHub: Script injections](https://docs.github.com/en/actions/concepts/security/script-injections)

## Run the code of a stranger with no rights

`pull_request_target` gives the secrets of the repository to a pull request of any person. If the job then runs that code, the person has the secrets.

**Incorrect (code from a fork runs with the rights of the repository):**

```yaml
name: preview
on: pull_request_target
permissions: {}
jobs:
  preview:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.head.sha }}
          persist-credentials: false
      - run: npm ci && npm run build
```

**Correct (the normal trigger gives a fork no secret and no right to write):**

```yaml
name: preview
on: pull_request
permissions: {}
jobs:
  preview:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: npm ci && npm run build
```

A bot that only adds a label or a comment can use the other trigger, if it never gets the code of the pull request.

**Prove it:** `grep -rn 'pull_request_target\|workflow_run\|issue_comment' .github` finds nothing, or each result runs no outside code.

Reference: [GitHub: Securely using pull_request_target](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)

## Also

- Protect the main branch: a pull request, a review of another person, and the checks. This is a setting of the host, so the user makes it.
- A change of `.github/` needs the review of an owner. Use `CODEOWNERS` with the rule of the branch.
- Do not use your own runner for a public repository: each pull request can run code on it.
- A job that makes a release uses no cache that a pull request can fill.
- Do not download a script and run it in one line. Fix its version and compare its checksum.

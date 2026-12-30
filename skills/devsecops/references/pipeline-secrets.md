# Secrets of the pipeline

These rules are for the keys that a job uses. How the running app gets its secrets is a rule for the code of the app.

## Log in to the cloud with no stored key

A cloud key in the settings of the repository never ends. Each job, each action and each package of the job can copy it.

**Incorrect (a key that works from any place, for years):**

```yaml
name: deploy
on:
  push:
    branches: [main]
permissions: {}
jobs:
  deploy:
    runs-on: ubuntu-24.04
    environment: production
    permissions:
      contents: read
    steps:
      - uses: aws-actions/configure-aws-credentials@789683517d297d8e6dae7a179e3ab5483a61a739 # v6.3.3
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: eu-central-1
      - run: aws s3 sync dist s3://example-app
```

**Correct (the host proves which job runs, and the cloud gives a login for minutes):**

```yaml
name: deploy
on:
  push:
    branches: [main]
permissions: {}
jobs:
  deploy:
    runs-on: ubuntu-24.04
    environment: production
    permissions:
      contents: read
      id-token: write
    steps:
      - uses: aws-actions/configure-aws-credentials@789683517d297d8e6dae7a179e3ab5483a61a739 # v6.3.3
        with:
          role-to-assume: arn:aws:iam::111122223333:role/deploy-example-app
          aws-region: eu-central-1
      - run: aws s3 sync dist s3://example-app
```

The role in the cloud must name the repository and the environment: `repo:<owner>/<name>:environment:production`. A repository made after 15 July 2026 has the numbers of the owner and the repository in this text: `repo:<owner>@<id>/<name>@<id>:environment:production`. With `repo:<owner>/*`, each repository of the owner can log in.

The user makes the role first. Then the job changes. After one good run, the user deletes the old key.

**Prove it:** a run from another branch cannot log in. The list of keys in the cloud does not have the old key.

Reference: [GitHub: OpenID Connect reference](https://docs.github.com/en/actions/reference/security/oidc)

## Give a secret to one step

A variable of the full job is in each step: also in `npm ci`, which runs scripts of packages.

**Incorrect (each step can read the token):**

```yaml
name: publish
on:
  release:
    types: [published]
permissions: {}
jobs:
  publish:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    env:
      REGISTRY_TOKEN: ${{ secrets.REGISTRY_TOKEN }}
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: npm ci && npm run build
      - run: ./publish.sh
```

**Correct (only the last step has it, and only in the environment with an approval):**

```yaml
name: publish
on:
  release:
    types: [published]
permissions: {}
jobs:
  publish:
    runs-on: ubuntu-24.04
    environment: production
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: npm ci && npm run build
      - run: ./publish.sh
        env:
          REGISTRY_TOKEN: ${{ secrets.REGISTRY_TOKEN }}
```

npm, PyPI, crates.io, RubyGems and NuGet accept the login of the host with no token ("trusted publishing"). Use it if the registry has it. Move the secret from the repository into the environment. Else each job can still read it.

**Prove it:** add `env | grep -c REGISTRY_TOKEN` to the build step for one run in a test branch. The count is 0.

Reference: [GitHub: Managing environments for deployment](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)

## Stop a secret before the commit

After the push, a secret is in each copy of the repository. The scan of the staged lines takes less than one second.

**Incorrect (a scan of the full history, after the push):**

```yaml
# .github/workflows/secrets.yml has the only scan
pre-commit:
  jobs: []
```

**Correct (the hook reads only the staged lines, and shows no secret):**

```yaml
# lefthook.yml
pre-commit:
  jobs:
    - name: secrets
      run: >-
        bash -o pipefail -c 'git diff --cached --no-ext-diff --no-textconv --no-color
        --src-prefix=a/ --dst-prefix=b/ | betterleaks stdin --git-diff --redact --no-banner'
```

This is the command for Betterleaks. A repository with Gitleaks keeps it: `gitleaks git --pre-commit --staged --redact --no-banner`. Add no `--validate` and no `--analyze`: they send the secret to its service. Run the same scanner in CI, because a person can skip a hook. Also turn on the push protection of the host.

**Prove it:** stage a file with a made-up token, such as `ghp_` and 36 random characters. The commit stops, and the output does not show the token. Then delete the file.

Reference: [Betterleaks: Scanning](https://github.com/betterleaks/betterleaks/blob/main/docs/scanning.md)

## Also

- A secret that is in a commit, a log or a chat is public. Replace it at its service first. Then look at its use. The removal from the history comes last, and it does not help alone.
- The host hides a secret in the log only in its exact form. Do not print a part, a JSON text or a base64 form of it.
- Write an owner and an end date for each secret that must stay.
- Each environment has its own role and its own keys.

# Release

A release must be the file that passed the checks. The team must be able to go back in minutes.

## Release only after the checks and an approval

Two jobs with no `needs` start at the same time. So the deployment runs although a test fails.

**Incorrect (starts next to the tests):**

```yaml
name: deploy
on:
  push:
    branches: [main]
permissions: {}
jobs:
  test:
    runs-on: ubuntu-24.04
    steps:
      - run: ./test.sh
  deploy:
    runs-on: ubuntu-24.04
    steps:
      - run: ./deploy.sh
```

**Correct (waits for the tests and for a person, one at a time):**

```yaml
name: deploy
on:
  push:
    branches: [main]
permissions: {}
jobs:
  test:
    runs-on: ubuntu-24.04
    steps:
      - run: ./test.sh
  deploy:
    needs: test
    runs-on: ubuntu-24.04
    environment: production
    concurrency: { group: production, cancel-in-progress: false }
    steps:
      - run: ./deploy.sh
```

The user sets the rule of the environment: who approves, and which branch can use it. The host keeps the record of each approval.

**Prove it:** make one test fail in a branch that uses the same jobs. The job `deploy` is skipped.

Reference: [GitHub: Managing environments for deployment](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)

## Prove where a file comes from

A person with the password of the registry uploads a different file. The deployment does not see the difference.

**Incorrect (uses what is there):**

```yaml
steps:
  - run: gh release download "$VERSION" --pattern app.tar.gz
  - run: ./deploy.sh app.tar.gz
```

**Correct (accepts only a file that this workflow of this repository made):**

```yaml
steps:
  - run: gh release download "$VERSION" --pattern app.tar.gz
  - run: gh attestation verify app.tar.gz --repo "$GITHUB_REPOSITORY" --signer-workflow "$GITHUB_REPOSITORY/.github/workflows/build.yml"
  - run: ./deploy.sh app.tar.gz
```

The build job makes the proof with `actions/attest` and the rights `id-token: write` and `attestations: write`. In a private repository, this needs GitHub Enterprise Cloud. Else sign with Cosign, or compare the digest that the build job gave.

**Prove it:** change one byte of the file. The step `verify` fails, and nothing is deployed.

Reference: [GitHub: Using artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations)

## Give production the file that staging ran

A second build can get another package or another base image. Then nobody tested the file that the customers use.

**Incorrect (each environment gets its own build):**

```yaml
jobs:
  staging:
    runs-on: ubuntu-24.04
    environment: staging
    steps:
      - run: ./build.sh && ./deploy.sh staging app.tar.gz
  production:
    needs: staging
    runs-on: ubuntu-24.04
    environment: production
    steps:
      - run: ./build.sh && ./deploy.sh production app.tar.gz
```

**Correct (one build, a test in staging, then the same file):**

```yaml
jobs:
  build:
    runs-on: ubuntu-24.04
    steps:
      - run: ./build.sh
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with: { name: app, path: app.tar.gz, if-no-files-found: error }
  staging:
    needs: build
    runs-on: ubuntu-24.04
    environment: staging
    steps:
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with: { name: app }
      - run: ./deploy.sh staging app.tar.gz && ./smoke.sh staging
  production:
    needs: staging
    runs-on: ubuntu-24.04
    environment: production
    steps:
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with: { name: app }
      - run: ./deploy.sh production app.tar.gz && ./smoke.sh production
```

`./smoke.sh` calls the main flow of the running app and compares its version. The settings and the secrets come from the environment, not from the file.

**Prove it:** the digest of the file is the same in the logs of the three jobs. Break the smoke test: the job `production` is skipped.

Reference: [GitHub: Store and share data](https://docs.github.com/en/actions/tutorials/store-and-share-data)

## Go back with one start

In an incident, a new build is slow, and it can fail. The last good file is ready.

**Incorrect (builds old code again, next to a deployment that runs):**

```yaml
name: rollback
on: workflow_dispatch
jobs:
  rollback:
    runs-on: ubuntu-24.04
    steps:
      - run: git checkout HEAD~1 && ./build.sh && ./deploy.sh production app.tar.gz
```

**Correct (a file that ran before, and never two deployments at the same time):**

```yaml
name: rollback
on:
  workflow_dispatch:
    inputs:
      version: { description: A release that ran in production before, required: true }
permissions: {}
jobs:
  rollback:
    runs-on: ubuntu-24.04
    environment: production
    permissions:
      contents: read
    concurrency: { group: production, cancel-in-progress: false }
    steps:
      - run: gh release download "$VERSION" --repo "$GITHUB_REPOSITORY" --pattern app.tar.gz
        env:
          GH_TOKEN: ${{ github.token }}
          VERSION: ${{ inputs.version }}
      - run: ./deploy.sh production app.tar.gz && ./smoke.sh production
```

A new deployment removes a rollback that waits, so stop the merges first. The setting `queue: max` also prevents this, but actionlint 1.7.12 does not know it. If the platform has its own command for the last version, use that command. Then revert the bad commit, or the next merge releases it again.

**Prove it:** go back in staging, and write down the minutes. The smoke test shows the old version.

Reference: [GitHub: Manually running a workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

## Also

- A change of the database must work with the old and the new code. Else you cannot go back.
- After a release, watch the errors and the slow requests. Write before it: how long, which number is bad, and who goes back. The user or the traffic gives these numbers.
- Give a risky change to few users first. With little traffic, start with the team, because a small part can be nobody.
- A switch in the code (feature flag) turns off a change with no release. Give it an owner and a date when the team deletes it.
- A preview of a pull request runs code that nobody reviewed. Give it its own account and test data, and no key of production. Make none for a fork. Delete it when the pull request closes.

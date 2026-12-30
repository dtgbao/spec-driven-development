# Release and monitoring

A release must be the file that passed the checks. After it, the team must see misuse before a customer tells them.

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
    concurrency:
      group: production
      cancel-in-progress: false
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

## Write an alert that says what to do

An alert for each error is noise, and people stop to read it. An alert for misuse needs a limit, an owner and a first step.

**Incorrect (each failure, and no next step):**

```yaml
groups:
  - name: security
    rules:
      - alert: LoginFailed
        expr: login_failed_total > 0
```

**Correct (an unusual number, for some minutes, with a first step):**

```yaml
groups:
  - name: security
    rules:
      - alert: ManyFailedLogins
        expr: sum(rate(login_failed_total[5m])) > 5 * sum(rate(login_failed_total[1d] offset 1d)) + 1
        for: 5m
        labels:
          severity: page
          owner: accounts-team
        annotations:
          summary: Failed logins are 5 times higher than yesterday
          runbook: docs/runbooks/failed-logins.md
```

**Prove it:** make failed logins in the test environment. The owner gets one message, and the page of the first step exists.

Reference: [Prometheus: Alerting](https://prometheus.io/docs/practices/alerting/)

## Also

- Write how to go back to the last version, and try it before you need it. A change of the database must work with the old and the new code.
- Give a risky change to few users first. Look at the errors, then give it to all.
- Good first alerts: many refused requests of one account, a new admin, a changed right, a secret that somebody reads from a new place, a log that stops.
- The logs of all parts go to one place, with one ID for each request. Set how long they stay. Only the people who need them can read them.
- After an incident, write the cause and one new test or alert. Do not write the name of a person.

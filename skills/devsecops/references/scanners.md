# Scanners

Checked: 2026-12-30

One tool for each row is sufficient. A tool that the repository has wins, if it still gets releases. The order is the number of stars on GitHub.

| Need | Options, most used first |
|---|---|
| Secrets | Gitleaks (only security fixes since 2026) · TruffleHog (asks each service if the secret works) · **Betterleaks** (from the author of Gitleaks) |
| Code | **Semgrep** (30 languages, one command) · CodeQL (follows data through the full program, free for public repositories) · Opengrep (a free copy of Semgrep) |
| Dependencies, images and resource files | **Trivy** (all three) · Grype (packages and images) · OSV-Scanner (packages, from Google) · Checkov (resource files) |
| Dependency updates | Renovate (each host, many settings) · **Dependabot** (a part of GitHub) |
| Workflow files | **zizmor** (security) · actionlint (syntax and types) |
| Running app | Nuclei (known weaknesses of many hosts) · **ZAP** (explores your own app) |

- **Secrets**: a repository with Gitleaks keeps it. A new hook gets Betterleaks. Use TruffleHog for one look through an old history.
- **Trivy**: in March 2026, a stranger replaced its action and some images with code that stole secrets. Fix the commit of the action and the digest of the image, and wait some days before an update.
- **Dependabot or Renovate**: outside GitHub, select Renovate.
- **Running app**: ZAP follows the links of an app, or reads its OpenAPI file. The baseline scan attacks nothing, so CI can run it. Select Nuclei for many hosts and products of others, or to repeat the test of one found weakness. Some of its templates can stop a server. Scan only a system that you own.
- No scanner finds a missing check of the owner of an item. Only a test does.

## Where each one runs

| Stage | Scan | Time | Command |
|---|---|---|---|
| Commit | Secrets in the staged lines | 1 second | the hook of `pipeline-secrets.md` |
| Pull request | Workflow files | seconds | `zizmor --min-severity medium .` |
| Pull request | Changed code | minutes | `semgrep scan --error --config p/default --metrics off --baseline-commit "$BASE"` |
| Pull request | Packages and resource files | minutes | `trivy fs --scanners vuln,misconfig --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 .` |
| Build | The image that you release | minutes | `trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 <image>` |
| Each week | All, also with no fix | no limit | `trivy fs .`, `trivy image <image>` and a scan of the full code |
| Test environment | The running app | minutes | `docker run -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t <address>` |

`$BASE` is the commit where the branch started. Look at the help of the installed version before you write a command.

## What stops a merge

Propose this rule. The team can change it.

| Finding | Result |
|---|---|
| A secret | Stop. Replace the secret at its service first |
| New, high or critical, with a fix | Stop |
| New, high or critical, with no fix | Report it with an owner and a date for the next look |
| Older than the change | Report it. It does not stop this change |

- Start a new scanner with reports only. Correct or close the old findings. Then let it stop a merge.
- A finding that is not true gets a comment with the reason at its line, not a new rule for the full repository.

## Do not add these

Terrascan, tfsec, kube-hunter, git-secrets, detect-secrets and docker-bench-security have no release for a long time, or point to another tool. If the repository has one, name the option of the table that does its work.

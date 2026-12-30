---
name: devsecops
description: "Build the way from a commit to the running system, protect it, or check a pipeline that exists. Has rules for merge checks, releases with a way back, secrets of a job, dependencies, containers, cloud resources and alerts, and a dated table of scanners. Use when a change adds or changes a CI/CD workflow, a Dockerfile, Terraform or Kubernetes files, a deployment or a package. Use also when a pipeline is slow, unreliable or unsafe, or when the user asks which security scanner to use. Not for weaknesses in the code of the app."
---

# DevSecOps

A pipeline has three qualities. It is correct: a bad change stops, and a good change passes. It is fast: people wait for it. It is safe.

The pipeline can change the running system, and it holds the keys. So a person who controls the pipeline controls the system. A safeguard prevents that, or limits the damage. A scan searches for known weaknesses. It does not replace a safeguard.

If another workflow sent you here, its steps, questions and formats win over the sections below.

## Build or protect a change

1. Read the files that exist: workflows, hooks, lock files, Dockerfiles, resource files. Name the host of the repository, the CI/CD tool and the cloud. Do not add a second tool for a job that one does already.
2. Find the commands that the developers use for the lint, the types, the tests and the build. The pipeline runs the same commands. A missing one is a decision of the user.
3. Compare the change with the signals below. Read only the files that match.
4. For a new or changed workflow, show one row for each job. Below the table, name the outside code that each job runs:

   | Job | Starts on | Runs | Needs | Rights and secrets | Stops the merge |
   |---|---|---|---|---|---|
   | `test` | Each pull request | `./test.sh`, with PostgreSQL | `changes` | Read the code. No secret | Yes, through `merge` |

5. Correct the rights and the keys first. Add a scan after that.
6. Give one row for each weakness that is real for this change:

   | Weakness | Safeguard | Place | Proof |
   |---|---|---|---|
   | The deploy job has a cloud key that never ends | A short login for this repository and branch | `.github/workflows/deploy.yml:12` | A run from another branch cannot log in |

7. Prove what you can on the computer: run the lint, test and build commands of the workflow, then the linters of its files. Never run a deployment or a release for this. For GitHub, these are `actionlint` and `zizmor`.
8. Name each step that only a person can do: a setting of the host, a role in the cloud, the deletion of an old key. Give the steps in order. The last one is the first run on the host, with one bad change that must fail. Only this run proves the triggers, the rights and the required check.

## Check what exists

Check the files that the user names, and the files that they use. Change nothing, also not in the cloud or on the host.

1. For each job, find the worst result if one outside action, one package or one pull request is bad.
2. Read the files that match its signal, and compare the job with them.
3. Find each bad change that can merge or go to production, and each good change that is blocked.
4. Report a weakness only if you can give the way: who does what, and what they get. Report a wrong check only if you can name the change that shows it. Report a slow job only with its measured time.
5. For each finding, give the `file:line`, the way, and the fix. Put the weaknesses first, then the wrong checks, then the speed. In each group, the largest damage comes first.
6. Name the settings that you cannot see in the files, such as the protection of a branch. Ask the user to look.

Answer in the chat. Change no file, unless the user asks for it.

## Rules

- **Fewest rights**: a job starts with the right to read, and gets one more right only for its own step.
- **Short keys**: a login that ends after minutes is better than a key in a store. A key in a store is better than a key in a file.
- **Fixed versions**: outside code has the version that a person looked at. A tag can move. A commit and a digest cannot.
- **Strangers get no secrets**: a job that runs code of an unknown person has no key and no right to write.
- **A check can fail**: a check that cannot stop a bad change is worse than none, because people trust it.
- **One command**: CI runs the same command as the computer of a developer.
- **A way back**: do not release what you cannot take back in minutes. If this is not possible, the user decides before the release.
- **One build**: test, scan and release the same file. Do not build it again for the production.
- **Early and again**: a hook on the computer is fast, but a person can skip it. The same check runs in CI.
- **A finding has an owner**: a scan that nobody reads is worse than no scan. Start with few rules.

## Signals

| Signal in the change | File |
|---|---|
| A lint, a test or a build in the pipeline, a required check, a slow or unreliable run | `references/merge-checks.md` |
| A new or changed workflow, an outside action, a trigger | `references/pipeline.md` |
| A key, a token or a password that a job uses, a hook before a commit | `references/pipeline-secrets.md` |
| A new package, a lock file, automatic updates | `references/dependencies.md` |
| A Dockerfile, an image, a compose file, a Kubernetes file | `references/containers.md` |
| Terraform or another resource file: a right, a network, a store, a database | `references/infrastructure.md` |
| A deployment, a release, a rollback, a preview | `references/release.md` |
| An alert, a log of the system | `references/monitoring.md` |
| A choice of a scanner, its stage, or which finding stops a merge | `references/scanners.md` |

## Another CI/CD tool or cloud

The examples use GitHub Actions, Docker, and Terraform for AWS. The rules are for each host and each cloud. For another one, find the same setting in its official docs and name the page. If it has no such setting, say so, and name the next best safeguard.

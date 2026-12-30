---
name: devsecops
description: "Protect the way from a commit to the running system, or check a pipeline that exists. Has rules for CI/CD workflows, secrets of a job, dependencies, containers, cloud resources, releases and alerts, and a dated table of scanners. Use when a change adds or changes a workflow, a Dockerfile, Terraform or Kubernetes files, a deployment or a package. Use also when the user asks which security scanner to use, where it runs, or if a pipeline is safe. Not for weaknesses in the code of the app."
---

# DevSecOps

The pipeline can change the running system, and it holds the keys. So a person who controls the pipeline controls the system. A safeguard prevents that, or limits the damage. A scan searches for known weaknesses. It does not replace a safeguard.

If another workflow sent you here, its steps, questions and formats win over the sections below.

## Protect a change

1. Read the files that exist: workflows, hooks, lock files, Dockerfiles, resource files. Name the host of the repository, the CI/CD tool and the cloud. Do not add a second tool for a job that one does already.
2. Write what each job can do: its rights, its secrets, who can start it, and which outside code it runs.
3. Compare the change with the signals below. Read only the files that match.
4. Correct the rights and the keys first. Add a scan after that.
5. Give one row for each weakness that is real for this change:

   | Weakness | Safeguard | Place | Proof |
   |---|---|---|---|
   | The deploy job has a cloud key that never ends | A short login for this repository and branch | `.github/workflows/deploy.yml:12` | A run from another branch cannot log in |

6. Name each step that only a person can do: a setting of the host, a role in the cloud, the deletion of an old key. Give the steps in order.

## Check what exists

Check the files that the user names, and the files that they use. Change nothing, also not in the cloud or on the host.

1. For each job, find the worst result if one outside action, one package or one pull request is bad.
2. Read the files that match its signal, and compare the job with them.
3. Report a finding only if you can give the way: who does what, and what they get.
4. For each finding, give the `file:line`, the way, and the fix. Put the largest damage first.
5. Name the settings that you cannot see in the files, such as the protection of a branch. Ask the user to look.

Answer in the chat. Change no file, unless the user asks for it.

## Rules

- **Fewest rights**: a job starts with the right to read, and gets one more right only for its own step.
- **Short keys**: a login that ends after minutes is better than a key in a store. A key in a store is better than a key in a file.
- **Fixed versions**: outside code has the version that a person looked at. A tag can move. A commit and a digest cannot.
- **Strangers get no secrets**: a job that runs code of an unknown person has no key and no right to write.
- **One build**: test, scan and release the same file. Do not build it again for the production.
- **Early and again**: a hook on the computer is fast, but a person can skip it. The same check runs in CI.
- **A finding has an owner**: a scan that nobody reads is worse than no scan. Start with few rules.

## Signals

| Signal in the change | File |
|---|---|
| A new or changed workflow, an outside action, a trigger | `references/pipeline.md` |
| A key, a token or a password that a job uses, a hook before a commit | `references/pipeline-secrets.md` |
| A new package, a lock file, automatic updates | `references/dependencies.md` |
| A Dockerfile, an image, a compose file, a Kubernetes file | `references/containers.md` |
| Terraform or another resource file: a right, a network, a store, a database | `references/infrastructure.md` |
| A deployment, a release, an alert, a log of the system | `references/release-and-monitoring.md` |
| A choice of a scanner, its stage, or what stops a merge | `references/scanners.md` |

## Another CI/CD tool or cloud

The examples use GitHub Actions, Docker, and Terraform for AWS. The rules are for each host and each cloud. For another one, find the same setting in its official docs and name the page. If it has no such setting, say so, and name the next best safeguard.

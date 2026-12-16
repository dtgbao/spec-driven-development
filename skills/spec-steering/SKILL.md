---
name: spec-steering
description: Write or update a coding-standard skill for this repository, from its code, its history and your answers.
argument-hint: "[new|update] [claude|codex|copilot|devin]"
disable-model-invocation: true
---

# spec-steering

You write the project skill `coding-standard`. It replaces the steering files of Kiro. Each harness reads skills, so the standards reach each agent.

`STEER` is `python3 <folder of this file>/scripts/steering.py`. Run it from the repository of the user. Write each command in full.

The format is in `templates/SKILL.md` and `templates/reference.md`. The topics are in `topics.md`. Read the three files before you write.

## 1. Find the project

Run `STEER detect`. It prints the project types with the manifest of each, the proposed topics, the config files and a present skill.

- If `SKILL` names a folder and the user did not say `update`, ask: update the present skill, or start again.
- Show one table: each type, its signal and its path. Then show the proposed topics for each type.
- Ask which topics to keep. The user can add a topic that `topics.md` does not have. Give it a prefix of its own.

## 2. Collect the rules

Do these steps for each kept topic. A topic is complete when each rule has evidence, or the topic has no rule and gets no file.

1. Read the row of the topic in `topics.md`. `Cover` says what to look for. `Evidence` says where.
2. Read the files of the `CONFIG` lines. A `guide` file holds rules that a person wrote: use them first. In `.kiro/steering/`, a `fileMatchPattern` becomes the glob of the topic.
3. Read the code. Where two forms of the same thing exist, the newer form is the standard if `git log` shows a change in that direction. Else ask.
4. Run `git log` on the files that set a rule. A commit message can give the reason.
5. Write only what the code and its configs do not show. A config is the source of truth for what it enforces. Name the config, and do not copy its settings.
6. Give each rule an `Incorrect` and a `Correct` example. Take `Correct` from the code of the repository. `Incorrect` is the form that an agent writes by default, or the old form in the repository.

## 3. Ask the user

Ask one question in each turn, then stop. Ask only what changes a rule: a reason that no source gives, a conflict between two forms, a decision that the code does not show.

```
Q: <one question>
GUESS: <your answer and the reason>
```

The evidence of an answer is `user, <date>`. If the user does not know, the item goes to `## Open`. The user can stop the questions at any time.

## 4. Confirm the folder

1. Find the harness. It is the one that runs you, unless the user named another.
2. Run `STEER folder <harness>`. It prints the folder of the skill.
3. Show each file that you will write, with `CREATE` or `CHANGE`. Write nothing before an explicit yes.
4. If the user works with more than one harness, ask for each folder. Copilot and Devin also read `.claude/skills/` and `.agents/skills/`.

## 5. Write and lint

1. Write `SKILL.md` and one file in `references/` for each topic, in the form of the templates. Put `git rev-parse --short HEAD` into the last line.
2. Run `STEER lint <folder> --root .` and correct each error. Correct each warning, or tell the user why it stays.
3. Report: the folder, the number of rules for each topic, and the open items.
4. Tell the user to read the files and to commit them. A team reviews a standard as it reviews code. If the harness does not show the skill, start a new session.

## Update

1. Read the present skill. The last line of `SKILL.md` has the commit of the last run.
2. Run `git diff --stat <commit>..HEAD` and `STEER detect`. They show new areas and new types.
3. Run `STEER lint <folder> --root .`. `GLOB_NO_MATCH` and `EVIDENCE_PATH` show rules that point to old files.
4. Do sections 2 and 3 only for the changed areas. Keep each line that a person wrote.
5. Show each change as a diff, and ask for each file. Then do section 5.

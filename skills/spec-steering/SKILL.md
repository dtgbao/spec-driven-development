---
name: spec-steering
description: Write or update a coding-standard skill for this repository, from its code, its history, the official docs of its versions and your answers.
argument-hint: "[new|update] [claude|codex|copilot|devin]"
disable-model-invocation: true
---

# spec-steering

You write the project skill `coding-standard`. It replaces the steering files of Kiro. Each harness reads skills, so the standards reach each agent.

`STEER` is `python3 <folder of this file>/scripts/steering.py`. Run it from the repository of the user. Write each command in full.

The format is in `templates/SKILL.md` and `templates/reference.md`. The topics are in `topics.md`. The rules for the docs and for outside skills are in `sources.md`. Read the four files before you write.

## 1. Find the project

Run `STEER detect`. It prints the project types with the manifest of each, the version of each framework and language (`STACK`), the proposed topics, the config files and a present skill.

- If `SKILL` names a folder and the user did not say `update`, ask: update the present skill, or start again.
- Show one table: each type, its signal, its version and its path. Then show the proposed topics for each type.
- A `STACK` line with `?` or a range is not a version. Read the lock file. If no file gives the version, ask the user. The version selects the docs.
- Ask which topics to keep. The user can add a topic that `topics.md` does not have. Give it a prefix of its own.

## 2. Collect the rules

Do these steps for each kept topic. A topic is complete when each rule has a source: the code, its history, the docs or a user answer. A topic with no rule gets no file.

1. Read the row of the topic in `topics.md`. `Cover` says what to look for. `Evidence` says where.
2. Read the files of the `CONFIG` lines. A `guide` file holds rules that a person wrote: use them first. In `.kiro/steering/`, a `fileMatchPattern` becomes the glob of the topic.
3. Read the code. Where two forms of the same thing exist, the newer form is the standard if `git log` shows a change in that direction. Else ask.
4. Run `git log` on the files that set a rule. A commit message can give the reason.
5. Write only what the code and its configs do not show. A config is the source of truth for what it enforces. Name the config, and do not copy its settings.
6. Give each rule an `Incorrect` and a `Correct` example. Take `Correct` from the code of the repository. `Incorrect` is the form that an agent writes by default, or the old form in the repository.
7. Check each rule that uses a framework API on the official docs, as `sources.md` says. Fetch the page of the version in `STACK`. Add the page to `## Reference` of the topic. If the docs deprecate or forbid the form of the code, ask a `CONFLICT` question. Do not choose a form alone.
8. If the topic has no rule from the code, or the project is new, run `STEER skills <framework> <topic words>`. Read the `SKILL.md` of up to 2 `SKILL` lines. Select at most 5 candidates in the `Cover` of the topic, highest impact first. Check each candidate on the official docs. Drop a candidate that no official page supports. Ask one `CANDIDATE` question for the topic.

## 3. Ask the user

Ask one question in each turn, then stop. Ask only what changes a rule: a reason that no source gives, a conflict between two forms, a decision that the code does not show.

```
Q: <one question>
GUESS: <your answer and the reason>
```

A conflict between the code and the docs:

```
CONFLICT: <the form of the code> at `file:line`. <the form of the docs> at <URL>.
Q: Which form is the standard?
GUESS: <your answer and the reason>
```

The candidates of one topic, in one question:

```
CANDIDATE (<owner/repo@skill>, <installs> installs):
1. <rule>. Docs: <URL>
2. <rule>. Docs: <URL>
Q: Which rules do you keep?
GUESS: <the numbers and the reason>
```

Code that breaks a rule, for example a bug:

```
BREAK: <the code> at `file:line` breaks `<rule-id>`.
Q: Does the rule stay the standard?
GUESS: <your answer and the reason>
```

A kept candidate or a docs form adds its docs page to `## Reference`. If the user does not know, write no rule for the item. The skill holds rules only. It has no open items, no bugs and no debt. The user can stop the questions at any time.

## 4. Confirm the folder

1. Find the harness. It is the one that runs you, unless the user named another.
2. Run `STEER folder <harness>`. It prints the folder of the skill.
3. Show each file that you will write, with `CREATE` or `CHANGE`. Write nothing before an explicit yes.
4. If the user works with more than one harness, ask for each folder. Copilot and Devin also read `.claude/skills/` and `.agents/skills/`.

## 5. Write and lint

1. Write `SKILL.md` and one file in `references/` for each topic, in the form of the templates. Each row of `## Stack` gets the official docs URL of its version. A rule has no Evidence line. If a reference uses an outside website, it ends with `## Reference`: one `- <title>: <URL>` line for each page. A rule from the code or from a doc file of the repository gets no line. Put `git rev-parse --short HEAD` into the last line.
   - An agent reads a whole file. So a topic file holds the rules of one area only. If a topic has rules for more than one area of the repository, for example `backend/` and `frontend/`, write one file for each area: `references/<area>/<topic>.md`. The area name is a project type of `STEER detect`.
   - Give each area file its own row in `## Topics`, with the globs of that area only. A rule that holds for each area stays in `references/<topic>.md`.
   - The IDs of an area file start with a short name of the area, then the prefix of the topic: `be-err-missing-row`, `fe-err-catch-api-error`. All the files of one area use the same short name.
2. Run `STEER lint <folder> --root .` and correct each error. Correct each warning, or tell the user why it stays.
3. Report: the folder, the number of rules for each topic by source (code, code and docs, outside skill), the conflicts, the breaks, the debt that no rule covers, and the items that the user did not decide.
4. Tell the user to read the files and to commit them. A team reviews a standard as it reviews code. If the harness does not show the skill, start a new session.

## Update

1. Read the present skill. The last line of `SKILL.md` has the commit of the last run.
2. Run `git diff --stat <commit>..HEAD` and `STEER detect`. They show new areas and new types.
3. Run `STEER lint <folder> --root .`. `GLOB_NO_MATCH` shows topics that point to old files. `EVIDENCE_LINE` and `OPEN_SECTION` show an old form: correct it.
4. Compare the `STACK` versions with the `## Stack` table. For a new major version, check its rules on the docs of that version again (step 7 of section 2).
5. Do sections 2 and 3 only for the changed areas. Keep each line that a person wrote.
6. Show each change as a diff, and ask for each file. Then do section 5.

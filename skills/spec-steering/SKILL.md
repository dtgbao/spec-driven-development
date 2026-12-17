---
name: spec-steering
description: Write or update a coding-standards skill for this repository, from its code, its docs, its other skills, the official docs of its versions and your answers.
argument-hint: "[new|update] [claude|codex|copilot|devin|shared]"
disable-model-invocation: true
---

# spec-steering

You write the project skill `coding-standards`. Each harness reads skills, so the standards reach each agent.

`STEER` is `python3 <folder of this file>/scripts/steering.py`. Run it from the repository of the user. Write each command in full.

The format is in `templates/SKILL.md` and `templates/reference.md`. The topics are in `topics.md`. The rules for the docs and for outside skills are in `sources.md`. Read the four files before you write.

Do the sections in order. Write no file before the yes of section 5. If you read this file after you started, go back to the first section that you did not do.

## 1. Find the project

Run `STEER detect`. It prints the project types and the manifest of each. `STACK` lines give the version of each framework and language. Then come the proposed topics, the config files and a present skill.

- `SKILL` can name a folder. If the user did not say `update`, ask: update the present skill, or start again?
- Show one table: each type, its signal, its version and its path. Then show the proposed topics for each type.
- A `STACK` line with `?` or a range is not a version. Read the lock file. If no file gives the version, ask the user. The version selects the docs.
- Ask which topics to keep. The user can add a topic that `topics.md` does not have. Give it a prefix of its own.

## 2. Audit the sources

Read all the sources before the first question about a rule. Each question must name a finding, so the audit comes first.

1. The `guide` lines of `CONFIG`: `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md` and docs such as `docs/coding-guidelines.md`. A person wrote these rules. Use them first.
2. The `skill` lines of `CONFIG`: the other skills of the project. Check each claim against the code: each path, symbol, command and flag. A false claim is a `CONFLICT`. Mark each skill:
   - `MERGE`: it holds coding rules. Its true rules go into the topics. Section 5 deletes it after a yes.
   - `KEEP`: it holds a workflow, for example a review or a release. If it repeats a rule, it gets a pointer to `coding-standards`.
3. The lint, format and type configs. Find what each one enforces. Do this before you count a pattern in the code, because a config can already enforce the pattern.
4. The code, and `git log` of the files that set a rule.
5. The official docs of each `STACK` version, as `sources.md` says.
6. The outside skills. Do this for each framework of `STACK`, also when the code has many rules:
   1. Run `STEER skills <framework> --standards`. It searches "coding standards", "best practices" and the framework name. It prints the 3 best `SKILL` lines: the skill of the framework team first, then the most installs.
   2. Read the `SKILL.md` and the rule files of each `SKILL` line on GitHub, as `sources.md` says.
   3. Each rule in the `Cover` of a kept topic, and valid for the `STACK` version, is a candidate. Section 3 checks it.
   4. If the script prints `SKILL none` or stops, continue. The report names the framework.

Keep a list of the findings: conflicts, breaks, false claims, and rules that no source states.

## 3. Collect the rules

Do these steps for each kept topic. A topic is complete when each rule has a source. A source is a guide, a skill, the code, its history, the docs or an answer. A topic with no rule gets no file.

1. Read the row of the topic in `topics.md`. `Cover` says what to look for. `Evidence` says where.
2. In `.kiro/steering/`, a `fileMatchPattern` becomes the `Applies to` globs of the topic.
3. Two forms of the same thing can exist. If `git log` shows a change to the newer form, the newer form is the standard. Else the two forms are a `CONFLICT`.
4. A commit message can give the reason for a rule.
5. Sort each rule. A linter, a type checker or a formatter can check a mechanical rule. An example is "no `print()`" (Ruff `T201`). Write no rule for a mechanical rule. If the config does not enable the check, add a lint proposal to the report. Name the tool, the rule code and the config line.
6. A config is the source of truth for what it enforces. Name the config, and do not copy its settings.
7. Give each rule an `Incorrect` and a `Correct` example. Take `Correct` from the code of the repository. `Incorrect` is the form that an agent writes by default, or the old form in the repository.
8. Check each rule that uses a framework API on the official docs, as `sources.md` says. Fetch the page of the version in `STACK`. Add the page to `## Reference` of the topic. If the docs deprecate or forbid the form of the code, the two forms are a `CONFLICT`. Do not choose a form alone.
9. Check each candidate of the topic, highest impact first. Add at most 5 candidates to a topic.
   - Find the official docs page of the candidate, as `sources.md` says. If no page supports it, drop it.
   - If the docs, the code, a guide or a skill of the project gives another form, the candidate is a `CONFLICT`. Ask it in round 1.
   - If a rule of the topic already says it, add only the docs page to `## Reference`.
   - If a linter can check it, it is a lint proposal (step 5).
   - Else add the rule to the topic. Do not ask about it. If the code has no `Correct` example, take it from the docs page.
10. If the topic still has no rule, run `STEER skills <framework> <topic words>`. Check its candidates in the same way.

## 4. Ask the user

Ask only about a finding of section 2 or 3. Never ask "Do you have more rules?" or another yes or no question about a whole topic. Such a question gets "yes" and no rule.

Ask in rounds. A round is one message, then stop. Skip a round with no item. Number each item, so that the user can answer it by its number.

| Round | Items |
|---|---|
| 1 | `CONFLICT` and `BREAK` items: `c1`, `c2`, ... |
| 2 | `NEW` items: `n1`, `n2`, ... |
| 3 | Reasons and decisions that no source gives: `q1`, `q2`, ... |

Each item gives 2 or 3 options and a `GUESS`: the number of your choice and the reason. End each round with one line: `Q: Answer each item by its number, or say "take your guesses".`

Two forms of the same thing, in the code, the docs, a guide or a skill:

```
c1. CONFLICT: <form A> at `file:line`. <form B> at <URL, `file:line` or `owner/repo@skill`>.
  1. <fix, for example: keep form A, and correct the doc>
  2. <fix>
  3. <fix>
  GUESS: <the number and the reason>
```

Code that breaks a rule, for example a bug:

```
c2. BREAK: <the code> at `file:line` breaks `<rule-id>`.
  1. Keep the rule. The code is a bug for the report.
  2. Drop the rule. The code is the standard.
  GUESS: <the number and the reason>
```

A rule that no guide, skill or config states, and that the code does not follow in each place. It comes from the docs, or from a form with few examples in the code:

```
n1. NEW `<rule-id>`: <the rule>. Source: <URL or `file:line`>.
  1. Keep it.
  2. Drop it.
  GUESS: <the number and the reason>
```

A reason or a decision that no source gives:

```
q1. <one question>
  1. <answer>
  2. <answer>
  GUESS: <the number and the reason>
```

A kept docs form adds its docs page to `## Reference`. If the user does not know, write no rule for the item. If the user says "take your guesses", use each `GUESS`. The skill holds rules only. It has no open items, no bugs and no debt. The user can stop the questions at any time.

## 5. Confirm the folder

1. Find the harness. It is the one that runs you, unless the user named another.
2. Run `STEER folder <harness>`. It prints the folder of the skill. If the team uses more than one harness, ask about `shared`: `.agents/skills/`. Codex, Copilot and Devin read it. Claude Code reads only `.claude/skills/`.
3. If it prints `IGNORED`, tell the user. They can commit with `git add -f`, or change the ignore rule.
4. Show each file that you will write, with `CREATE`, `CHANGE` or `DELETE`. `DELETE` is for each `MERGE` skill of section 2.
5. List each rule from an outside skill: its ID, its skill and its docs page. The user can drop a rule before the yes.
6. Write nothing before an explicit yes.

## 6. Write and lint

1. Write `SKILL.md` up to `## When to Apply`, then the reference of the first topic. Use the form of the templates. Run `STEER index <folder> --write`, then `STEER lint <folder> --root .`. Correct each error before you write the next reference.
2. Write the other references in the same form:
   - Under each rule heading, write bullets: what goes wrong without the rule, then the reason. One idea on each line. A sentence has 20 words or fewer.
   - Under the title of each reference, write `Applies to:` with the globs or a kind of task. An example task is "a commit or a pull request".
   - `## When to Apply` has one bullet for each task of this repository that the rules cover. An example task is "Add or change an API endpoint".
   - A rule has no Evidence line. If a reference uses an outside website, it ends with `## Reference`: one `- <title>: <URL>` line for each page. A rule from the code or from a doc file of the repository gets no line.
3. An agent reads a whole file. So a topic file holds the rules of one area only.
   - A topic can have rules for more than one area, for example `backend/` and `frontend/`. Then write one file for each area: `references/<area>/<topic>.md`. The area name is a project type of `STEER detect`. A rule that holds for each area stays in `references/<topic>.md`.
   - Each ID of an area file starts with a short name of the area, then the prefix of the topic. Examples: `be-err-missing-row`, `fe-err-catch-api-error`. All the files of one area use the same short name.
4. Run `STEER index <folder> --write`. It writes `## How to Use`, `## Topics` and `## Quick Reference` at the end of `SKILL.md`, from the references. Do not edit the three sections by hand.
5. Run `STEER lint <folder> --root .` and correct each error. Correct each warning, or tell the user why it stays.
6. Delete each `MERGE` skill that the user approved. Give each `KEEP` skill that repeats a rule a pointer to `coding-standards`.
7. Report these items:
   - The folder.
   - The number of rules for each topic, by source: guide or skill, code, code and docs, outside skill.
   - The outside skills that you read, and each framework with no skill.
   - The conflicts and their answers, and the breaks.
   - The lint proposals.
   - The debt that no rule covers, and the items that the user did not decide.

   A repository with no linter config, or with a config of few rules, is a finding of the report.
8. Tell the user to read the files and to commit them. A team reviews a standard as it reviews code. If the harness does not show the skill, start a new session.

## Update

1. Read the present skill. Run `git log -1 --format=%h -- <folder>`. It gives the last commit of the skill. An old skill can also have the commit in its last line: "Generated by spec-steering from commit <hash>."
2. Run `git diff --stat <commit>..HEAD` and `STEER detect`. They show new areas, new types and new skills.
3. Run `STEER lint <folder> --root .`. These findings show an old form:
   - `INDEX_STALE` and `APPLIES_TO`: run `STEER index <folder> --write`. It moves each glob of an old Topics table or Quick Reference into the `Applies to` line of its reference.
   - `FRONTMATTER` with `name: coding-standard`: rename the folder and the name to `coding-standards`. Use `git mv`.
   - `OLD_SECTION`: remove `## Product`, `## Tech Stack` and `## Structure`.
   - `SECTION_MISSING` for `When to Apply`: write the section, as step 2 of section 6 says.
   - `RULE_BULLET`, `LONG_SENTENCE`, `EVIDENCE_LINE`, `OPEN_SECTION` and `IMPACT_LINE`: correct the rule.
4. Compare the `STACK` versions with the versions in the docs URLs of the references. For a new major version, check its rules on the docs of that version again (step 8 of section 3).
5. Do sections 2 to 4 only for the changed areas. Keep each rule that a person wrote.
6. Show each change as a diff, and ask for each file. Then do section 6.

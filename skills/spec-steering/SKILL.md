---
name: spec-steering
description: Write or update a coding-standards skill for this repository, from its code, its docs, its other skills, the official docs of its versions and your answers. With readme, write the project overview in README.md.
argument-hint: "[new|new spec <name>|update|readme] [claude|codex|copilot|devin|shared]"
disable-model-invocation: true
---

# spec-steering

You write the project skill `coding-standards`. Each harness reads skills, so the standards reach each agent.

`STEER` is `python3 <folder of this file>/scripts/steering.py`. Run it from the repository of the user. Write each command in full.

```
coding-standards/
  SKILL.md                        When to Apply, and one line for each rule. The script writes the lines
  rules/_topics.md                the title and the order of each topic, and the files of each area
  rules/<topic>/<area>-<rule>.md  one rule: the title, the impact, the reason and two examples
```

The areas are `be`, `fe`, `mobile` and `desktop`. A rule for all areas has no area in its name. The ID of a rule is its path: `error-handling/be-missing-row`.

The format is in `templates/SKILL.md`, `templates/_topics.md` and `templates/rule.md`. The topics are in `topics.md`. The rules for the docs and for outside skills are in `sources.md`. Read the five files before you write.

For `readme`, do only the section `Readme` at the end of this file.

For `new spec <name>`, read the section `New project` first. It changes sections 1 to 6.

Do the sections in order. Write no file before the yes of section 5. If you read this file after you started, go back to the first section that you did not do.

## 1. Find the project

Run `STEER detect`. It prints the project types and the manifest of each. `STACK` lines give the version of each framework and language. Then come the proposed topics, the config files and a present skill.

- `SKILL` can name a folder. If the user did not say `update`, ask: update the present skill, or start again?
- Show one table: each type, its signal, its version and its path. Then show the proposed topics for each type.
- A `STACK` line with `?` or a range is not a version. Read the lock file. If no file gives the version, ask the user. The version selects the docs.
- Ask which topics to keep. The user can add a topic that `topics.md` does not have.

## 2. Audit the sources

Read all the sources before the first question about a rule. Each question must name a finding, so the audit comes first.

1. The `guide` lines of `CONFIG`: `README.md`, `AGENTS.md`, `CLAUDE.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md` and docs such as `docs/coding-guidelines.md`. A person wrote these rules. Use them first.
2. The `skill` lines of `CONFIG`: the other skills of the project. Check each claim against the code: each path, symbol, command and flag. A false claim is a `CONFLICT`. Mark each skill:
   - `MERGE`: it holds coding rules. Its true rules go into the topics. Section 5 deletes it after a yes.
   - `KEEP`: it holds a workflow, for example a review or a release. If it repeats a rule, it gets a pointer to `coding-standards`.
3. The lint, format and type configs. Look at the manifests, the settings and the CI files, for each language. Name each language with no tool as a gap. Find what each config enforces. Do this before you count a pattern in the code, because a config can already enforce the pattern.
4. The decision records. Run `python3 <folder of this file>/../spec-adr/scripts/adr.py find`, and read each accepted record. A record already gives its decision, so no rule repeats it.
5. The code, and `git log` of the files that set a rule.
6. The official docs of each `STACK` version, as `sources.md` says.
7. The outside skills. Do this for each main part of the stack, also when the code has many rules. Never install one.
   1. Run `STEER skills <framework> --standards`. It searches "coding standards", "best practices" and the framework name. It prints the 3 best `SKILL` lines: the skill of the framework team first, then the most installs.
   2. Make 1 or 2 more searches with the subjects of the kept topics, for example `STEER skills react composition patterns`.
   3. Read the `SKILL.md` and the rule files of each `SKILL` line on GitHub, as `sources.md` says.
   4. Each rule in the `Cover` of a kept topic, and valid for the `STACK` version, is a candidate. It must fit code that exists, or code that the approach of a new project will create. Section 3 checks it.
   5. If the script prints `SKILL none` or stops, continue. The report names the framework.

Keep a list of the findings: conflicts, breaks, false claims, and rules that no source states.

## 3. Collect the rules

### The filter

A rule is only for what nothing else catches. An agent reads the rules in each task, so each extra rule makes the others weaker. Apply the filter to each rule of each source: a guide, a skill, the code, the docs, the user or an outside skill.

| What catches it | Then |
|---|---|
| A linter, a formatter, a type checker, or a custom lint rule that is easy to write | A proposal: the tool, the rule code and the settings file |
| A normal test of the feature | A proposal: what the test must show |
| An accepted decision record | Nothing. The record is the source |
| A present rule | Nothing. Add only the docs page, if it is missing |

The question for a test: if an agent breaks the rule, does the feature give a wrong result?

- **Yes, so leave it out:** an amount of money, the type of an error, a status code, a limit, a missing check of an input.
- **No, so keep it:** the result is correct, but the structure, the speed, the security or the behavior at the same time is worse. A normal test does not show it.

| Rule | Result of the filter |
|---|---|
| Keep each amount in a Decimal | Out. A test of the fee fails |
| No `print()` | Out. Ruff `T201` |
| Change a loan only in a method of Library | Keep. The code works, and the next loan rule is missed |
| Do not call a blocking function in a coroutine | Out, if the linter of the project has the rule. Else keep |
| Read the row again in the transaction that changes it | Keep. A test with one user passes |

A rule that goes against an accepted record is a question to the user.

### The steps

Do these steps for each kept topic. A topic is complete when each rule has a source. A topic with no rule gets no folder. There is no limit on the number of rules.

1. Read the row of the topic in `topics.md`. `Cover` says what to look for. `Evidence` says where.
2. In `.kiro/steering/`, a `fileMatchPattern` becomes the globs of the topic.
3. Two forms of the same thing can exist. If `git log` shows a change to the newer form, the newer form is the standard. Else the two forms are a `CONFLICT`.
4. A commit message can give the reason for a rule.
5. Apply the filter. Keep a list of the proposals.
6. Give each rule an `Incorrect` and a `Correct` example. Take `Correct` from the code of the repository. `Incorrect` is the form that an agent writes by default, or the old form in the repository. Both examples give the same result to the user of the feature. If they do not, a test catches the rule.
7. Check each rule that uses a framework API on the official docs, as `sources.md` says. Fetch the page of the version in `STACK`. Add the page to `## Reference` of the rule. If the docs deprecate or forbid the form of the code, the two forms are a `CONFLICT`. Do not choose a form alone.
8. Check each candidate of an outside skill:
   - Write the rule in your own words, with names of this repository. Do not copy its text or its code.
   - Find the official docs page, as `sources.md` says. With no page, `sources.md` tells when the skill itself can be the source.
   - If the docs, the code, a guide or a skill of the project gives another form, the candidate is a `CONFLICT`. Ask it in round 1.
   - Else add the rule. The user sees it in section 5.
9. If the topic still has no rule, run `STEER skills <framework> <topic words>`. Check its candidates in the same way.

## 4. Ask the user

Ask only about a finding of section 2 or 3. Never ask "Do you have more rules?" or another yes or no question about a whole topic. Such a question gets "yes" and no rule.

Ask in rounds. A round is one message, then stop. Skip a round with no item.

| Round | Items |
|---|---|
| 1 | Conflicts: two forms of the same thing. Breaks: code that breaks a rule |
| 2 | New rules: a rule that no guide, skill or config states |
| 3 | Reasons and decisions that no source gives |

The words conflict, break and new are for you. Do not show them to the user. Do not show item codes such as `c1` or the word `GUESS`. Each question must stand alone, because a question tool shows only the question and its options.

Each question has these parts:

- A title of 2 to 4 words that names the subject, for example "Commit titles" or "Vue script style". It is not a number or a code.
- The finding, with its place: `file:line`, a URL or `owner/repo@skill`. Then the question.
- 2 or 3 options. Each option is the full answer in a few words, for example "Use Conventional Commits". It is not a number.
- Your choice first, with "(Recommended)" at the end of its label. Give its reason in one sentence.

### With a question tool

Use the question tool of the harness, if it has one. Examples: `AskUserQuestion` in Claude Code, `askQuestions` in GitHub Copilot, `request_user_input` in Codex.

- Send one call for each round. If the tool takes fewer questions than the round has, send more calls.
- The title goes into the header field. The finding and the question go into the question field.
- Each option label is the answer. The description of the option gives the effect, and the reason for your choice.
- Do not write the questions in the chat as well.

Example of one question:

```
header:   Commit titles
question: Commit titles mix Conventional Commits (`feat: ...`) and plain sentences in `git log`. No commitlint config exists. Which form is the standard?
options:
  - Conventional Commits (Recommended): `type: subject`. Add commitlint to the lint proposals. The recent commits and the bot commits use it.
  - Plain sentence: an imperative sentence with no type.
  - No rule: the skill says nothing about commit titles.
```

### With no question tool

Write the round in the chat. Number each question. Give each option a letter.

```
**1. Commit titles.** Commit titles mix Conventional Commits (`feat: ...`) and plain sentences in `git log`. No commitlint config exists. Which form is the standard?
   a. Use Conventional Commits, and add commitlint to the lint proposals (Recommended). The recent commits and the bot commits use it.
   b. Use a plain imperative sentence.
   c. Write no rule.
```

End the round with one line: `Answer with a number and a letter for each question, for example "1a 2b". Or say "use the recommendations".`

### Options for each kind of item

- Conflict: one option for each form, and the fix, for example "Keep form A, and correct the doc".
- Break: "Keep the rule, and report the code as a bug" or "Drop the rule, and make the code the standard".
- New rule: "Add the rule" or "Drop the rule". Give the source in the question.
- Reason or decision: 2 or 3 answers.

### The answers

A kept docs form adds its docs page to `## Reference` of the rule. Apply the filter also to an answer of the user. If a tool or a test catches it, say so and offer the proposal. If the user does not know, write no rule for the item. If the user says "use the recommendations", or "take your guesses", use each recommended option. The skill holds rules only. It has no open items, no bugs and no debt. The user can stop the questions at any time.

## 5. Confirm the folder

1. Find the harness. It is the one that runs you, unless the user named another.
2. Run `STEER folder <harness>`. It prints the folder of the skill. If the team uses more than one harness, ask about `shared`: `.agents/skills/`. Codex, Copilot and Devin read it. Claude Code reads only `.claude/skills/`.
3. If it prints `IGNORED`, tell the user. They can commit with `git add -f`, or change the ignore rule.
4. Show each file that you will write, with `CREATE`, `CHANGE` or `DELETE`. `DELETE` is for each `MERGE` skill of section 2.
5. Show the list of the rules, grouped by topic: the ID, the title and the source. Mark a rule of an outside skill, and a rule that has only a skill as its source. The user can drop a topic or a rule before the yes.
6. Write nothing before an explicit yes.

## 6. Write and lint

1. Write `SKILL.md` up to `## When to Apply`, `rules/_topics.md` and the rules of the first topic. Use the form of the templates. Run `STEER index <folder> --write`, then `STEER lint <folder> --root .`. Correct each error before you write the next topic.
2. Write the other rules in the same form:
   - One file has one rule. The title is the full rule, because an agent often reads only that line.
   - Write bullets below the frontmatter: what goes wrong without the rule, then the reason. One idea on each line. A sentence has 20 words or fewer.
   - `## When to Apply` has one bullet for each task of this repository that the rules cover. An example task is "Add or change an API endpoint".
   - A rule has no Evidence line. If a rule uses an outside page, it ends with `## Reference`: one `- <title>: <URL>` line for each page. A rule from the code or from a doc file of the repository gets no line.
3. Select the area of each rule. A script gives an agent only the rules whose globs match its files.
   - A rule for one area starts with the area: `rules/error-handling/be-missing-row.md` and `rules/error-handling/fe-catch-api-error.md`. Both are in one topic.
   - `_topics.md` has one line for each area of a topic. Write globs that match also the files that do not exist yet, for example `backend/**/*.py`.
   - A topic with no files, such as `git-workflow`, has a kind of task: "when you write a commit".
4. Run `STEER index <folder> --write`. It writes `## How to Use` and `## Rules` at the end of `SKILL.md`. Do not edit the two sections by hand.
5. Run `STEER lint <folder> --root .` and correct each error. Correct each warning, or tell the user why it stays.
6. Delete each `MERGE` skill that the user approved. Give each `KEEP` skill that repeats a rule a pointer to `coding-standards`.
7. Report these items:
   - The folder.
   - The number of rules for each topic, by source: guide or skill, code, code and docs, outside skill.
   - The number of rules that the filter left out, and what catches them.
   - The outside skills that you read, and each framework with no skill.
   - The conflicts and their answers, and the breaks.
   - The proposals for a linter and for a test. The user can start a spec for them.
   - The debt that no rule covers, and the items that the user did not decide.

   A gap in the tools, or a config of few rules, is a finding of the report. The next `/sdd:spec new` offers the missing tools.
8. Tell the user to read the files and to commit them. A team reviews a standard as it reviews code. If the harness does not show the skill, start a new session.

## Update

1. Read the present skill. Run `git log -1 --format=%h -- <folder>`. It gives the last commit of the skill. An old skill can also have the commit in its last line: "Generated by spec-steering from commit <hash>."
2. Run `git diff --stat <commit>..HEAD` and `STEER detect`. They show new areas, new types and new skills.
3. Run `STEER lint <folder> --root .`. These findings show an old form:
   - `OLD_LAYOUT`: tell the user that each rule gets its own file. After a yes, run `STEER split <folder>`. It needs a commit of the skill first. Then apply the filter of section 3 to each rule. Show the rules that the filter leaves out, with what catches each one. The user decides about each topic. Keep in `## Reference` only the pages that the rule uses.
   - `FRONTMATTER` with `name: coding-standard`: rename the folder and the name to `coding-standards`. Use `git mv`.
   - `OLD_SECTION`: remove `## Product`, `## Tech Stack` and `## Structure`.
   - `SECTION_MISSING` for `When to Apply`: write the section, as step 2 of section 6 says.
   - `INDEX_STALE`: run `STEER index <folder> --write`.
   - `RULE_BULLET`, `LONG_SENTENCE`, `EVIDENCE_LINE` and `OPEN_SECTION`: correct the rule.
4. Compare the `STACK` versions with the versions in the docs URLs of the rules. For a new major version, check its rules on the docs of that version again (step 7 of section 3).
5. Read the decision records that are newer than the last commit of the skill. A rule that a record now decides goes out.
6. Do sections 2 to 4 only for the changed areas. Keep each rule that a person wrote.
7. Show each change as a diff, and ask for each topic. Then do section 6.

## New project

`new spec <name>` writes the standards of a project that has no code yet. The design of the spec `<name>` waits for them. Its session is a different one, so the files are your only source.

Do the sections 1 to 6 with these changes:

1. **Section 1:** read these files in `.specs/<name>/` in place of the manifests: `requirements.md`, `.flow/interview.md` and, if it exists, `.flow/options.md`. `interview.md` has the approach, the library list `| Need | Choice | Why |`, and the design approach with the folder tree that the user selected. These choices are final: do not ask about them again.
   - `STEER detect` finds no project type here. Take the types from the library list and the tree, and the topics from `topics.md`.
   - Take the version of each library from its package registry, for example `npm view <package> version`. Show the versions in the table.
   - Propose only topics that the requirements and the libraries need. A topic with no rule today can come later, with `update`.
2. **Section 2:** no code, no lint config and no decision record exists, so skip steps 3 to 5. Do steps 1, 2, 6 and 7. The approach in `interview.md` takes the place of the records: no rule repeats it.
   - The library list has the rows Lint, Format and Types. Read the rule list of these tools. They catch their rules from the first task.
3. **Section 3:** a rule comes from the docs, an outside skill, a guide or the user. The examples use the names of the requirements and the tree, not `foo`.
   - Write the proposals of the filter to `.specs/<name>/checks.md`, in the form of `templates/checks.md`. The design reads that file. A lint setting goes into the first task, and a test into the task of its feature.
   - `code-conventions` has one rule for the folders: what each folder of the tree holds, and what it can import. Take it from "Can import" in the file of the selected design approach. `overview.md` in `../design-approaches/references/backend/` or `frontend/` names the file. If that skill is not installed, take the rule from the tree and its comments. If the user selected a request-scoped commit, one more rule says that no other code commits.
   - The globs of `_topics.md` use the folders of the tree.
4. **Section 4:** only round 2 and round 3 have items. Ask about a choice that the docs leave open and that changes many files, for example the form of an error answer.
5. **Section 6:** the warning `GLOB_NO_MATCH` is correct for now, because the files do not exist. Each other finding needs a correction.
6. **The end:** in `.specs/`, change only `checks.md` of this spec. Tell the user that the standards are ready, and give `/sdd:spec continue <name>` for the session of the spec. If another session started you and you can send it a message, tell it the same.

## Readme

You write the project overview in `README.md`. A person reads it first. An agent finds it through one line in `AGENTS.md`: `Project overview: README.md`. The overview is not part of the `coding-standards` skill.

The format is in `templates/README.md`. Read it before you write. Keep its section order. The sections Project structure, Tech stack and Commands are necessary. Write an optional section only if a source gives its content.

1. Run `STEER detect`. Each `STACK` line gives a version for Tech stack. Each project type gives an area heading.
2. Read the sources:
   - The present `README.md`, the `guide` lines of `CONFIG`, `.kiro/steering/product.md`, `tech.md`, `structure.md` and `docs/`.
   - The manifests and the lock files.
   - The task files: `Taskfile.yml`, `Makefile`, `justfile`, the `scripts` of `package.json` and the root scripts.
   - The folders to depth 3. Read `git log` of a folder if its purpose is not clear.
3. Ask only about facts that the code does not give. Examples are the purpose, the users, the domain terms and the URLs. Use the rounds and the question form of section 4. If the user does not know, leave the section out.
4. Write the sections:
   - Project structure: the root files and folders that a new developer needs. Give each line a short comment. Use the area names of Tech stack.
   - Key conventions: rules about folders and layers only. A rule about a library goes into the `coding-standards` skill.
   - Tech stack: one `###` for each area of the tree, in the order of the request path. Take each version from a `STACK` line.
   - Commands: one command on each line, with a comment. Use the task runner of the repository, if it has one.
   - Configuration: the place of the configuration and the variables that change the behavior. Never write the value of a secret.
5. If `README.md` exists, keep each section and each paragraph that a person wrote. Change only the sections of the template. Put a section that is not in the template after the section that comes before it now.
6. Show the change as a diff. Also show the line for `AGENTS.md`, and for `CLAUDE.md` if it does not contain `@AGENTS.md`. If `AGENTS.md` does not exist, show it as `CREATE`. Write nothing before an explicit yes.
7. Write the files. Run `STEER readme README.md` and correct each finding:
   - `README_SECTION`: add the section, or move it to its place in the order.
   - `TREE_PATH` and `COMMAND_PATH`: correct the path from the repository. Do not create a file to match the README.
   - `STACK_VERSION`: take the version from the lock file.
   - `POINTER`: add the line `Project overview: README.md`.
8. Report the sources of each section. Also report the open questions and the sections that you left out. Tell the user to read the README and to commit it.

To update the overview, run `STEER readme README.md` first. Its findings show the stale parts. Then do steps 2 to 8 for those parts only.

# Phase: a new project

Goal: the user selects each library, the folders, the coding standards and the verify skill, before the design exists. Only a repository with no source code needs this file.

| Output of `next` | Do |
|---|---|
| `NEW PROJECT` | Section 1, together with `approach.md` |
| `ASK folders` | Sections 2 and 3 |
| `WAIT` | Section 4 |

## 1. The library list

No code uses a library yet, so the user sees the full list. Show it below the approaches of `approach.md`, for the recommended one:

| Need | Choice | Why |
|---|---|---|
| Language of the server | Python 3.14 | The team knows it. TypeScript is the other option |
| Framework of the server | FastAPI | … |
| Lint, Python | Ruff | … |
| Format, Python | Ruff | … |
| Types, Python | ty | … |

- Go through each row of the tables of the platforms. Give one row for each need that the requirements have: languages, frameworks, database, servers, components, tests. A need with no use stays out.
- Give the rows `Lint`, `Format` and `Types` for each language. A language with a compiler needs no row `Types`. If the user wants no tool, the choice is `None`. `approach` refuses a list with no row `Lint` or `Format`.
- `Why` has a fact of the user, and the next option of the table. Never write a choice as a fact, for example "the dashboard will be React".
- A library that a manifest or `CLAUDE.md` names is a decision of the user. Its `Why` names the file, and you ask no question about it.
- Check each version in the package registry. Your memory is old.

Ask two rounds:

1. The approach, and one question for each main part with a real alternative: the language and framework of the server, the frontend, the database. Give 2 or 3 options, with your choice first.
2. The rest of the list, after you changed it for the answers of round 1: "Do you want these libraries?" Name each one in the question. In the same round, ask one question for each language about its lint, format and type tools. If the project has accounts, payments or private data, also offer Semgrep.

Then write the final list into the `Q:` text, as the table `| Need | Choice | Why |`. `approach` refuses a new project with no such table, and it refuses `--none`. After it, `next` gives the step for the folders: section 2.

## 2. Prepare the folders

1. Read `## Layouts` in the table of each platform that the user selected.
   - More than one app: give each app its own folder with its own manifest and tests, such as `server/`, `web/` and `e2e/`. This is the default.
   - Apps that share code in one language: a workspace, with `apps/<app>/` and `packages/<name>/`.
2. For a platform with no layout, run `TOOL research <name> "Folder layout of <framework>"` and start `spec-explorer` with its `BRIEF` line. Do not search the web yourself.
3. Show 2 or 3 layouts in the chat before you ask. Each one is a tree with the real names of this project. Then give one table: what each layout keeps together, when it is better, and what it costs.
4. A tree has the top 2 or 3 levels only. Each folder has a comment that says what goes into it. `design.md` adds the files.
5. Recommend one, with a fact of the user or of the requirements as the reason.

## 3. Ask one round

Ask only the parts on the `ASK` line. A part that is not there exists already. Use one call of the question tool:

| Part | Question | Options |
|---|---|---|
| `folders` | "Which folder layout do you want?" | The layouts that you showed |
| `standards` | "Do you want coding standards before the design?" Say that another session writes them, and that the design waits | Yes, now · No |
| `verify` | "Do you want a skill that starts the app and uses it as you do?" Say that the last task of this plan creates it, and that each later spec ends with this check | One option for each tool that fits · No |

- For the tools, read only the table of section 2 of the `VERIFY_GUIDE` file. Recommend the first tool of the surface.
- For more than one app, ask which app gets the verify skill first.

Record the round, and do what the command prints:

```
TOOL project <name> --standards yes|no --verify <folder>|no --tool "<tool>" - <<'ANSWER'
Q: <the layouts, the recommendation and the other questions>
A: <exact words of the user for each question>

```text
server/
├── app/                   # the routes, the services and the models
└── tests/
web/
└── src/
```
ANSWER
```

- The ` ```text ` block is the tree that the user selected. The lint compares the top folders of `design.md` with it.
- `<folder>` is the folder of the new skill: `.claude/skills/verify-<app>` in Claude Code, `.github/skills/verify-<app>` in Copilot, and `.agents/skills/verify-<app>` in Codex, Devin or a team with more than one harness.
- Leave out `--standards` or `--verify` if the `ASK` line does not have it.

## 4. Wait for the coding standards

`WAIT` says what is not complete. The skill `coding-standards` comes from another session, because its work would fill this one. Write no design before it.

- **If you have a tool that starts a new session:** start one in this same folder, with no worktree, and use the `PROMPT` line as its prompt. Then tell the user which session to open, because it asks them questions.
- **Else:** give the user the `COMMAND` line for a new session.

In each case, give the `CONTINUE` line for later, and stop. Do not read or change the files of the other session.

When the user or the other session says that the standards are ready, run `TOOL next <name>`. It lints the skill, and then gives the brief. If the user no longer wants to wait, run `TOOL project <name> --standards no`.

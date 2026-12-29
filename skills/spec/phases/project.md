# Phase: a new project

Goal: the user selects each library, the design approach with its folders, the coding standards and the verify skill, before the design exists. Only a repository with no source code needs this file.

| Output of `next` | Do |
|---|---|
| `NEW PROJECT` | Section 1, together with `approach.md` |
| `ASK approach` | Sections 2 and 3 |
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

- Go through each row of the tables of the platforms. With no table for a platform, use the needs of another table as a checklist, and `TOOL research` for the options. Give one row for each need that the requirements have: languages, frameworks, database, servers, components, tests. A need with no use stays out.
- Give the rows `Lint`, `Format` and `Types` for each language. A language with a compiler needs no row `Types`. If the user wants no tool, the choice is `None`. `approach` refuses a list with no row `Lint` or `Format`.
- `Why` has a fact of the user, and the other options by their use. Never write a choice as a fact, for example "the dashboard will be React".
- A library that a manifest or `CLAUDE.md` names is a decision of the user. Its `Why` names the file, and you ask no question about it.
- Check each version in the package registry. Your memory is old.

Ask two rounds:

1. The approach, and one question for each main part with a real alternative: the language and framework of the server, the frontend, the database. Show every option that fits in the chat first, as "Show the options" of `SKILL.md` says.
2. The rest of the list, after you changed it for the answers of round 1: "Do you want these libraries?" Name each one in the question. In the same round, ask one question for each language about its lint, format and type tools. If the project has accounts, payments or private data, also offer Semgrep.

Then write the final list into the `Q:` text, as the table `| Need | Choice | Why |`. `approach` refuses a new project with no such table, and it refuses `--none`. After it, `next` gives the step for the design approach: section 2.

## 2. Show the design approaches

Do sections 1 and 2 of `design-approach.md`. They come after the library list, because the options depend on the framework.

## 3. Ask one round

Ask only the parts on the `ASK` line. A part that is not there exists already. Use one call of the question tool:

| Part | Question | Options |
|---|---|---|
| `approach` | The first question of section 3 of `design-approach.md`, one for each app | The design approaches that you showed |
| `standards` | "Do you want coding standards before the design?" Say that another session writes them, and that the design waits | Yes, now · No |
| `verify` | "Do you want a skill that starts the app and uses it as you do?" Say that the last task of this plan creates it, and that each later spec ends with this check | One option for each tool that fits · No |

- For the tools, read only the table of section 2 of the `VERIFY_GUIDE` file. Recommend the first tool of the surface.
- For more than one app, ask which app gets the verify skill first.
- If the round has more than 4 questions, ask about the design approaches first.

Record the round, and do what the command prints:

```
TOOL project <name> --design "<app>=<design approach>" --standards yes|no --verify <folder>|no --tool "<tool>" - <<'ANSWER'
Q: <the design approaches with their trade-offs, the recommendation and the other questions>
A: <exact words of the user for each question>

```text
server/
├── app/
│   ├── routers/       # HTTP
│   ├── services/      # the rules
│   ├── repositories/  # the queries
│   └── models/        # the tables
└── tests/
web/
└── src/
    ├── app/           # the routes and the providers
    └── features/
        └── <feature>/ # one feature
```
ANSWER
```

- Give `--design` one time for each app, with the name that you showed: `--design "server=Layered" --design "web=By type"`.
- The ` ```text ` block is the tree that the user selected. The gate of the design shows each new folder that the tree does not have.
- `<folder>` is the folder of the new skill: `.claude/skills/verify-<app>` in Claude Code, `.github/skills/verify-<app>` in Copilot, and `.agents/skills/verify-<app>` in Codex, Devin or a team with more than one harness.
- Leave out `--standards` or `--verify` if the `ASK` line does not have it.

## 4. Wait for the coding standards

`WAIT` says that the skill does not exist yet. The skill `coding-standards` comes from another session, because its work would fill this one. Write no design before it.

- **If you have a tool that starts a new session:** start one in this same folder, with no worktree, and use the `PROMPT` line as its prompt. Then tell the user which session to open, because it asks them questions.
- **Else:** give the user the `COMMAND` line for a new session.

In each case, give the `CONTINUE` line for later, and stop. Do not read or change the files of the other session.

When the user or the other session says that the standards are ready, run `TOOL next <name>`. It gives the brief when the skill exists. If the user no longer wants to wait, run `TOOL project <name> --standards no`.

# Phase: the folders and the skills of a new project

Goal: the user selects the folders, and says if the project gets coding standards and a verify skill, before the design exists. `next` gives the brief only after the answers. This step runs only in a repository with no source code.

If `next` printed `WAIT`, go to section 3.

## 1. Prepare the folders

1. Read `## Layouts` in the table of each platform that the user selected.
   - More than one app: give each app its own folder with its own manifest and tests, such as `server/`, `web/` and `e2e/`. This is the default.
   - Apps that share code in one language: a workspace, with `apps/<app>/` and `packages/<name>/`.
2. For a platform with no layout, run `TOOL research <name> "Folder layout of <framework>"` and start `spec-explorer` with its `BRIEF` line. Do not search the web yourself.
3. Show 2 or 3 layouts in the chat before you ask. Each one is a tree with the real names of this project. Then give one table: what each layout keeps together, when it is better, and what it costs.
4. A tree has the top 2 or 3 levels only. Each folder has a comment that says what goes into it. `design.md` adds the files.
5. Recommend one, with a fact of the user or of the requirements as the reason.

## 2. Ask one round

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

## 3. Wait for the coding standards

`WAIT` says what is not complete. The skill `coding-standards` comes from another session, because its work would fill this one. Write no design before it.

- **If you have a tool that starts a new session:** start one in this same folder, with no worktree, and use the `PROMPT` line as its prompt. Then tell the user which session to open, because it asks them questions.
- **Else:** give the user the `COMMAND` line for a new session.

In each case, give the `CONTINUE` line for later, and stop. Do not read or change the files of the other session.

When the user or the other session says that the standards are ready, run `TOOL next <name>`. It lints the skill, and then gives the brief. If the user no longer wants to wait, run `TOOL project <name> --standards no`.

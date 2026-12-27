# Phase: the design approach

Goal: the user selects how each app divides its code, together with its folders, before the design exists. `project.md` sends you here for a new project. `next` sends you here for a repository with code, if the user asked for another structure.

An **approach** is the way to build this change, for example a job queue. A **design approach** is the structure of the code, for example Layered. Always use the two words, because the user sees both.

## 1. Prepare the options

1. Read the file on the `APPROACHES` line. Then read `overview.md` in `approaches/backend/` or `approaches/frontend/` next to it, or both. Read the file of each option that you show with `sed '/^## Code$/,$d' <file>`. This prints all but its code.
2. The backend files use FastAPI. They are also for a server in another language: read "Other languages and frameworks" in the overview. For the folder names of that framework, run `TOOL research <name> "Folders of <framework> for <options>"` and start `spec-explorer` with its `BRIEF` line. Do the same for a client that the frontend overview does not have. Do not search the web yourself.
3. For more than one app, give each app its own folder with its own manifest and tests, such as `server/`, `web/` and `e2e/`. This is the default. Apps that share code in one language can use a workspace, with `apps/<app>/` and `packages/<name>/`. Each app gets its own design approach.
4. Take 2 or 3 options for each app: the default, and each other one whose "When to use" fits a fact of the requirements.
5. Offer an addition, such as CQRS, only if a criterion needs it. Name the criterion. It is an option with its base: "Layered + Event-driven".
6. In a repository with code, the structure of today is always one option. Take it from `.flow/exploration/architecture.md`. If the file does not name it, run `TOOL explore <name> architecture`.

## 2. Show each option in the chat

The question tool cannot show a diagram or a tree, so show them before you ask. Never ask with only the names. Do not read the code of an option before the answer. If the user asks how the code of an option looks, read that file in full and show its rule and its calls. Each option has these parts, in this order:

1. Its name as a heading, with "(recommended)" for your choice.
2. The flow diagram of the file, with a real use case of the requirements.
3. The folder tree, with the real names of this project. A line has 58 characters or less.
4. **Good** and **Bad**, one line each.

Then give one table that compares them:

| | Layered (recommended) | Vertical slice |
|---|---|---|
| The rules are in | `services/` | The folder of each feature |
| A new feature touches | 4 folders | 1 folder |
| Better when | Features share rules | Features change alone |
| Cost | A service can grow too large | Two slices can repeat a rule |

- The tree of the file has the files of one use case. Replace them with the folders of this project, and add the ones of "Also add".
- A tree shows each folder down to the level where the design can add its own. A folder that repeats has a placeholder: `<feature>/`. Each folder has a comment that says what goes into it.
- The tree has each top folder, also the ones that stay as they are. The lint refuses a new file in a folder that the tree does not have.
- Recommend one, with a fact of the user or of the requirements as the reason. If no fact decides, recommend the default.
- For a new server that saves data, add one line about the commit: the service commits, and a request-scoped commit is the other choice. The backend overview compares them. For DDD + Hexagonal, say only that the adapter commits when it saves. Ask no question about it. If the user selects request-scoped, write it into the answer.
- In a repository with code, add a row to the table: the modules that each option moves.

## 3. Ask

Use one call of the question tool:

| Question | When | Options |
|---|---|---|
| "Which design approach do you want for `<app>`?" | One for each app | The names that you showed. The description has the main reason and the top folders |
| "How far does the move go?" | A repository with code | `One module at a time`, `All code now` |

- Recommend one module at a time. This spec then moves only the modules of the request. If the change touches each module, recommend all code now.
- In a new project, the questions of section 3 of `project.md` are in the same round.
- If the user keeps the structure of today, record it in the same way, with `--move none`.

A question for other options is not an answer: read `options.md`.

## 4. Record

For a new project, use the command in `project.md`. For a repository with code:

```
TOOL project <name> --design "<app>=<design approach>" --move all|modules|none - <<'ANSWER'
Q: <the design approaches with their trade-offs, and the recommendation>
A: <exact words of the user for each question>

```text
app/
├── features/
│   └── <feature>/  # the route, the rules and the queries
└── models/         # the tables
tests/
```
ANSWER
```

- Give `--design` one time for each app. The name is the one that you showed, for example `server=Layered`. `design.md` uses the same words.
- The ` ```text ` block is the full tree that the user selected, with all apps.
- Then do what the command prints.

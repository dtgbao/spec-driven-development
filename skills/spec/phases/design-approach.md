# Phase: the design approach

Goal: the user selects how each app divides its code, together with its folders, before the design exists. `project.md` sends you here for a new project. `next` sends you here for a repository with code, if the user asked for another structure.

An **approach** is the way to build this change, for example a job queue. A **design approach** is the structure of the code, for example Layered. Always use the two words, because the user sees both.

## 1. Prepare the options

Read the file on the `APPROACHES` line, and do its section "Prepare the options" with these changes:

- The facts come from the requirements and from the libraries that the user selected. For an addition, name the criterion that needs it.
- Do not search the web yourself. For the folder names of another framework, or for a client with no file, run `TOOL research <name> "Folders of <framework> for <options>"`. Start `spec-explorer` with its `BRIEF` line.
- Take the structure of today from `.flow/exploration/architecture.md`. If the file does not name it, run `TOOL explore <name> architecture`.
- **No `APPROACHES` line:** the skill with the design approaches is not installed. Run `TOOL research <name> "Design approaches for <framework>, with their folders"` for each app. Show the options of `.flow/options.md` in the form of section 2.

## 2. Show each option in the chat

The question tool cannot show a diagram or a tree, so show them before you ask. Never ask with only the names. Show every option that fits, in the order that "Show the options" of `SKILL.md` gives. Do the section "Show each option" of the `APPROACHES` file: for each option its flow diagram, its folder tree, **Good** and **Bad**, and then one table that compares them.

- Use a real use case of the requirements in the diagram.
- The gate of the design shows each new folder that the tree does not have. So the tree needs each top folder, and each folder down to the level where the design can add its own.
- The reason of the recommendation is a fact of the user or of the requirements.
- If the user selects another commit than the default, write it into the answer.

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

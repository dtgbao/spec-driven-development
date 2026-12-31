---
name: design-approaches
description: "Select the structure of the code of an app: where the rules live, which folders exist, and what each folder can import. Has Layered, DDD + Hexagonal, Vertical slice, CQRS and Event-driven for servers, and feature folders, MVVM, DDD and modules for React, React Native, Flutter, iOS, Android, Electron, Tauri and Windows, each with its folder tree and example code. Use when you start an app, change its folders, or ask where a piece of code belongs. Use also when the user asks about clean architecture, project structure or layers. Not for the selection of libraries."
---

# Design approaches

A design approach says where the rules live, how the code is divided, and which way the imports point. With one approach, each later change has one clear place.

## Rules

- **One for each app**: a server and a web app are two choices. Each one has its own folders.
- **The facts select it**: count the rules, the states and the features that the requirements name. A popular name is not a fact. If no fact decides, take the default.
- **It comes with its folders**: the tree and the approach are one choice. Add only the folders that the change needs.
- **Imports go one way**: each folder has a list of what it can import. An import against that direction is a defect, also if the code runs.
- **One place for a rule**: the approach names the place. No route, screen or query repeats the rule.
- **On a server, ask where the rules live. On a frontend, ask where the state lives.**
- **The server owns each rule that a client shows early**: a user can change the client. A desktop app with its data on the computer owns its rules in its main process.
- **It wins over the general rules of layers and modules**: for example, a port with one adapter is correct in Hexagonal.
- **An addition needs a requirement**: CQRS and events cost more code and more tests. Add one only for a need of today.
- **Hexagonal on a frontend is rare**: use it only if the client owns many rules, for example an editor, or an app that works offline.
- **An app that exists keeps its approach**, until the user selects another one. Then the behavior stays the same during the move.

## Files

Read the overview of the platform first. It lists the options with their files, and the default comes first. Each design approach is one file.

| Platform | Overview |
|---|---|
| A server, a library or a command, in any language | `references/backend/overview.md` |
| React, React Native, Flutter, iOS and macOS, Android, Electron, Tauri, Windows with .NET | `references/frontend/overview.md` |

The part Code is the last one of each file, and it is long. It shows the place of each rule and the calls. The selected libraries and folders win over its own.

## Prepare the options

If another workflow sent you here, its steps, questions and formats win over this section and the next ones.

1. List the facts: the platform, the rules, the states, the features, the size of the team, and the libraries that are already selected.
2. Read the overview. Then read the file of each option that you show with `sed '/^## Code$/,$d' <file>`. This prints all but its code.
3. Take every option that fits, for each app: the default, and each other one whose "When to use" fits a fact. Leave out an option that needs another library than the selected one.
4. In a repository with code, the structure of today is always one option. Compare the folders and the imports of three modules with the files to find its name.
5. Offer an addition, such as CQRS, only if a requirement needs it. Name the requirement. It is an option with its base: "Layered + Event-driven".
6. For more than one app, give each app its own folder with its own manifest and tests, such as `server/`, `web/` and `e2e/`. This is the default. Apps that share code in one language can use a workspace, with `apps/<app>/` and `packages/<name>/`. Each app gets its own design approach.
7. The backend files use FastAPI. They are also for a server in another language: read "Other languages and frameworks" in the overview. Take the folder names from the official docs of that framework. Do the same for a client that has no file here. Mark each fact that you could not check as `not checked`.

## Show each option

Show the options in full before you ask, because a name alone does not show the structure. Do not read the code of an option before the answer. If the user asks how the code of an option looks, read that file in full and show its rule and its calls. Each option has these parts, in this order:

1. Its name as a heading, with "(recommended)" for your choice.
2. The flow diagram of the file, with a real use case of the app.
3. The folder tree, with the real names of this project.
4. **Good** and **Bad**, one line each.

Then give one table that compares them:

| | Layered (recommended) | Vertical slice |
|---|---|---|
| The rules are in | `services/` | The folder of each feature |
| A new feature touches | 4 folders | 1 folder |
| Better when | Features share rules | Features change alone |
| Cost | A service can grow too large | Two slices can repeat a rule |

- The tree of the file has the files of one use case. Replace them with the folders of this project, and add the ones of "Also add".
- A tree shows each folder down to the level where a change can add its own. A folder that repeats has a placeholder: `<feature>/`. Each folder has a comment that says what goes into it.
- The tree has each top folder, also the ones that stay as they are.
- Recommend one, with a fact as the reason. If no fact decides, recommend the default.
- For a new server that saves data, add one line about the commit: the service commits, and a request-scoped commit is the other choice. The backend overview compares them. For DDD + Hexagonal, say only that the use case commits through a port. If a requirement changes two aggregates or two modules together, name that requirement and show the choices: make them one, use an event, or use the same commit. Ask no separate question about the commit.
- In a repository with code, add a row to the table: the modules that each option moves.

## After the answer

- A direct question gets its answer in the chat. Change no file, unless the user asks for it.
- Before you write code, read the selected file in full. Each new file goes into a folder of the tree, and each import obeys "Can import".
- In a repository with code, move one module at a time. The behavior stays the same.

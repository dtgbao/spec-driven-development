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

## Tables

The folder `approaches` has two folders. Read the file `overview` of the one that you need first: it lists the options with their files, and the default comes first. Each design approach is one file.

| Platform | Folder |
|---|---|
| A server, a library or a command, in any language | `backend` |
| React, React Native, Flutter, iOS and macOS, Android, Electron, Tauri, Windows with .NET | `frontend` |

The part Code is the last one of each file, and it is long. Read it only for the selected option. It shows the place of each rule and the calls. The selected libraries and folders win over its own.

# Interface at the root

## When to use

- A web app exists, and it gets a desktop version.

## Flow

```text
WINDOW            BRIDGE             MAIN PROCESS
page -> hook ->   electron/preload   ->   service (rules) -> store
```

## Folder hierarchy

```text
electron/
├── main/       # the handlers, the rules, the queries
└── preload/    # the bridge, with no logic
src/            # the web app, with its own folders
shared/         # the types of the messages
tests/
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `electron/main/` | The rules and the data | `shared/` |
| `electron/preload/` | The bridge | `shared/` |
| `src/` | The screens | `shared/`. Never `electron/` |

## Good and Bad

- **Good:** The web app keeps its folders and its build.
- **Bad:** Two kinds of code share the root, so it is less clear where a file runs.

## Code

The code is the same as in `process-folders.md`. Only the folders are different.

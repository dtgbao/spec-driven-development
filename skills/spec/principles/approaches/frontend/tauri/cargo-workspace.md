# Cargo workspace

## When to use

- A second program uses the same Rust code, for example a command or a server.

## Flow

```text
page -> hook -> invoke -> command -> core crate (rules) -> SQLite
second program ----------------------^
```

## Folder hierarchy

```text
src/            # the window, with its feature folders
src-tauri/
├── capabilities/  # which window can call which command
└── src/           # the commands, the start of the app
crates/
└── <name>/     # the rules and the queries
tests/
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `src/` | The screens, with no rule | Only the commands |
| `src-tauri/src/` | One thin function for each call | `crates/` |
| `crates/<name>/` | The rules and the data | No Tauri crate |

## Good and Bad

- **Good:** The compiler refuses a Tauri type in the rules.
- **Bad:** There is one more manifest for each crate.

## Code

The code is the same as in `process-folders.md`. Only the folders are different.

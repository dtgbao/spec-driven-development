# Stack: Tauri 2

Checked: 2026-12-25

For the interface and its lint, format and types, use the table of React in the browser. Tauri 3 is an alpha.

| Need | Options, most used first |
|---|---|
| Calls between the window and Rust | **Tauri commands**, with a capability for each window |
| Types of the calls in TypeScript | **ts-rs** · Specta |
| Database | **rusqlite** · sqlx (async, with migrations) · Diesel |
| Small settings | **Store plugin** |
| Secrets | **keyring** · Stronghold plugin (asks for its own password) |
| Updates | **Updater plugin** |
| Tests of the full app | **WebdriverIO** with its Tauri service |
| Lint of the Rust part | **Clippy** |
| Format of the Rust part | **rustfmt** |

## Layouts

- **The Tauri default**: `src/` for the interface, `src-tauri/src/commands/`, `src-tauri/src/domain/`, `src-tauri/capabilities/`, `tests/`
- A Cargo workspace (Rust code that a second program uses): `src/`, `src-tauri/`, `crates/<name>/`, `tests/`

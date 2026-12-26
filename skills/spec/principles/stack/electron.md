# Stack: Electron

Checked: 2026-12-25

For the interface, and for lint, format and types, use the table of React in the browser.

| Need | Options, most used first |
|---|---|
| Build | **electron-vite** · Electron Forge with its Vite plugin (experimental) · vite-plugin-electron |
| Installer | **electron-builder** · Electron Forge (the choice of the Electron team) |
| Calls between the window and the main process | **contextBridge**, with Zod to check each message |
| Database | **better-sqlite3** · sqlite3 |
| Queries and migrations | **Drizzle** · Prisma |
| Small settings | lowdb · **electron-store** (made for Electron) |
| Secrets | **safeStorage** |
| Updates | **electron-updater** (with electron-builder) · update-electron-app (with Forge) |
| Tests of the full app | **Playwright** · WebdriverIO |

## Layouts

- **One folder for each process** (the electron-vite docs): `src/main/`, `src/preload/`, `src/renderer/src/`, `src/shared/` for the types of the messages, `tests/`
- The interface at the root (a web app that exists): `electron/main/`, `electron/preload/`, `src/`, `tests/`

# How to write `verify-<app>/SKILL.md`

Headings are exact, because the lint reads them. Replace each `<…>`. Leave out `Helpers` if there is no script.

````markdown
---
name: verify-<app>
description: Start <App> (<surface>) and use it as a user does, with evidence. Use to prove that a feature works in the running app, or to reproduce a bug in it. Not for writing tests.
---

# Verify <App>

**Surface:** <web app at http://localhost:4310>. **Tool:** <agent-browser 0.27.0>. **Fallback:** <the tool for another harness>, or none.

The features and their steps are in [features/README.md](features/README.md).

## Launch

Needs: <Docker, Node 22, the variable `X` from `.env.example`>.

```bash
<each command, from an empty state to a usable app: install, services, migrations, seed data, start>
```

**Ready:** <the log line, and the first screen that a user can use>

**Second instance:** <the port and the data folder of this run>, or "not possible, because <reason>. Stop if one runs".

## Doctor

One check that changes nothing. Run it after `Launch`, and each time a result looks wrong.

```bash
<process, version or commit, port, login>
```

**Good:** <the output>

## Drive

```bash
<the real commands of the tool for this app: open, look, act, wait>
```

- <How to find an element in this app: role, label, `data-testid`, prompt text>
- <How to log in, with the seed account from `<file>`>

## Evidence

Put all files in the folder that the prompt gives.

- Before: <command>
- After: <command>
- Side effect: <the query, file or log that shows it>

## Cleanup

```bash
<stop only what Launch started, by process id or project name. Delete its data folder>
```

The evidence stays.

## Helpers

- `<scripts/name.sh>`: <what it does>. Call: `<the full command>`
````

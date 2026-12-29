---
name: tech-stack
description: "Select the library, framework, database or tool for a need of an app, or check if a part of today still fits. Has tables of the most used options for Python servers, React, iOS and macOS, Android, Flutter, React Native, Electron, Tauri and Windows, and for infrastructure: cloud resources as code, CI/CD and load tests. Use when you start an app, add a dependency, or compare two libraries, and before you build a queue, a retry, a cache, a form or a dialog by hand. Use also when the user asks which library or stack to use, or for something better than the present one. Not for the folder structure of the code."
---

# Tech stack

A need that many apps have already has a library that many teams use and test. Take it, and write only the code of your domain.

## Select a library

If another workflow sent you here, its steps, questions and formats win over this section.

1. Write each need in a few words, with its platform. Example: "a slow job after a request, Python".
2. Find what the repository uses for it today, with one `file:line`. List each limit of the user: the budget, the host, the languages that the team knows.
3. Read the table of the platform, and find the row of the need. Read no other table.
4. If there is no table or no row, read the official docs of the platform. Then compare the registry pages of the candidates that most teams use. Mark each fact that you could not check as `not checked`.
5. Remove each option that breaks a limit. Name it and its limit in one line.
6. Show every option that fits in one table, the most used first. The way of today is one of them, if it is possible:

   | Option | Better when | Cost | Source |
   |---|---|---|---|
   | Handmade queue (today) | Few jobs, and a lost job is not a problem | No retry | `src/queue.py:12` |
   | Celery with Redis | A job needs a retry or a schedule | One more server to run | The table for Python |

7. Recommend one, with a fact of the user as the reason. If the way of today is the best one, say so.

For the question "does this part still fit?", compare the code with the signs below. Give the `file:line` of each sign.

Answer in the chat. Change no file, unless the user asks for it.

## Rules

- **The need comes first**: name what the change must do. A part with no need stays out: with no slow work, there is no queue.
- **What the app has wins**: use the library that the repository has for a need. Do not add a second one for the same need. The only exception is a move that the user approved: name the old part, and what must move before it goes away.
- **Take, do not build**: a queue, a retry, a request cache, a form, a dialog or a theme of your own needs a reason that the user knows. Name the fact that each library fails.
- **A stated limit wins**: a budget, a host, or a language that the team knows can remove the default. Then take the next option.
- **Each server costs**: a broker, a workflow server and an event log are systems that somebody must run. Say so.
- **The parts fit each other**: a component library brings its theme and its controls. A framework brings its input check and its dependency injection.
- **One real alternative**: name it, and say which fact of the project decides. "Popular" alone is not a fact.
- **Check before you name**: look in the package registry for the version, the last release and a beta status. Your memory is old.

## Tables

Each platform has one table, and the infrastructure has one for all platforms. Read only the tables of the change. The options are in the order of their use, and the default is bold. `Checked:` has the date of the last check.

| Platform | Table |
|---|---|
| A server in Python | `references/python.md` |
| React in the browser | `references/react.md` |
| iOS and macOS | `references/apple.md` |
| Android | `references/android.md` |
| Flutter, React Native | `references/flutter.md`, `references/react-native.md` |
| Electron, Tauri, Windows with .NET | `references/electron.md`, `references/tauri.md`, `references/windows.md` |
| Cloud resources, CI/CD, load tests | `references/infrastructure.md` |

## Signs that a part no longer fits

| Part of today | Signs |
|---|---|
| Handmade task queue | The change needs a retry, a schedule, progress, a second worker, or jobs that survive a restart |
| Data of a server in a global store | Each view repeats the loading, error, refetch and retry code by hand |
| Handmade queries | The same mapping is in many places, or a table changes with no migration |
| Handmade components or forms | Each one has its own focus, keyboard or check code |
| A flow in a status column | A step must wait for days, continue after a crash, or undo earlier steps |

A popular library is not a sign. A later feature counts only if the user or a file of the repository names it.

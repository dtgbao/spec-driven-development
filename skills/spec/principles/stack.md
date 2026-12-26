# Stack

A need that many apps have already has a library that many teams use and test. Take it, and write only the code of your domain.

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

The folder `stack` has one table for each platform. Read only the tables of the change. The options are in the order of their use, and the default is bold. The folder layouts below a table are for a new app: an app that exists keeps its own.

| Platform | Table |
|---|---|
| A server in Python | `python` |
| React in the browser | `react` |
| iOS and macOS | `apple` |
| Android | `android` |
| Flutter, React Native | `flutter`, `react-native` |
| Electron, Tauri, Windows with .NET | `electron`, `tauri`, `windows` |

## Signs that a part no longer fits

| Part of today | Signs |
|---|---|
| Handmade task queue | The change needs a retry, a schedule, progress, a second worker, or jobs that survive a restart |
| Data of a server in a global store | Each view repeats the loading, error, refetch and retry code by hand |
| Handmade queries | The same mapping is in many places, or a table changes with no migration |
| Handmade components or forms | Each one has its own focus, keyboard or check code |
| A flow in a status column | A step must wait for days, continue after a crash, or undo earlier steps |

A popular library is not a sign. A later feature counts only if the user or a file of the repository names it.

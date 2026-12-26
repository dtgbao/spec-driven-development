# Phase: the interview about the approach

Goal: the user selects how to build the change, with its new libraries and servers, before the design exists. `next` gives the brief only after the answer.

## 1. The goal, only in design-first

`next` says that the brief comes after `agree`. Read the request. Ask one round about the goal, the people, the success and the limits, only for what the request does not give. Then do step 3 "Agree" of `requirements.md`. The rule against technical topics does not apply here. Continue below.

## 2. A bugfix: is the fix critical?

Read `.flow/diagnosis.md`. The fix is critical if it changes one of these: a public interface, stored data, the owner of a state, a dependency, or more than one module.

- Not critical: run `TOOL approach <name> --none "local fix: <file and reason>"`. Do not ask the user. Do what it prints.
- Critical: do the steps below. The approaches are ways to fix the cause. One of them is the smallest fix that is safe.

## 3. Explore

Read the files on the `IN` line first. Then start the explorers that you need, all in one message, 3 at most with the research:

```
TOOL explore <name> architecture stack
TOOL research <name> "<need, with its platform>" "<need>"
```

| Explorer | Use it when |
|---|---|
| `architecture` | The repository has code. It finds the modules, the callers, the data and the tests that the change touches |
| `stack` | The change touches a part that can be too small now, for example a handmade queue |
| `research` | A need, or a way to build something, has no row in the tables of the platform |

The tables are in the folder `stack/` next to the `STACK` file. Read only the tables of the platform. Do not search the web yourself.

## 4. Interview

Ask one round about the limits that decide between the approaches. Ask only what the files do not answer:

- What the team knows, where the app runs, its budget and its load.
- Each `PARKED` wish: a firm limit or a preference.
- Each decision record or technical decision that the request conflicts with, and which one applies.
- Each part with a sign: may the change replace it?

Record it with `TOOL log`. Do not open the requirements again. If an answer changes one, read `sync.md`.

## 5. Show the approaches

Sketch 2 or 3 approaches that are really different: another owner of the state, another boundary of the modules, or another way to run the work. Two names for one approach is one approach.

Show them in the chat before you ask: one small diagram or call tree for each approach, then one table.

| | A: Job queue (recommended) | B: In the request |
|---|---|---|
| How | The route saves a job. A worker sends it | The route sends it |
| New parts | Celery with Redis | None |
| Better when | The request must not wait | Few jobs |
| Cost | One more server to run | A slow answer, and no retry |

- The way of today is one approach, if it is possible. So is each solution that the request or a `PARKED` wish names.
- A new part comes from the table of the platform, or from `options.md`. If a source is `not checked`, say so.
- For an `ASKED` line, one approach must answer it.
- Name each server, broker and event log that somebody must run.
- For a part with signs, give its `file:line` and the callers. The choices are: keep it, use the new part only for this feature, or move everything now. If the change touches each caller, recommend to move everything. Else recommend the second one, and name the caller that stays.
- An approach that breaks a limit of the user has no column. Name it and the limit in one line below the table.
- Recommend one, with a fact of the user as the reason.

**`NEW PROJECT` on the output of `next`:** no code uses a library yet, so the user sees the full list. Show it below the approaches, for the recommended one:

| Need | Choice | Why |
|---|---|---|
| Language of the server | Python 3.14 | The team knows it. TypeScript is the other option |
| Framework of the server | FastAPI | … |
| Lint, Python | Ruff | … |
| Format, Python | Ruff | … |
| Types, Python | ty | … |

- Go through each row of the tables of the platforms. Give one row for each need that the requirements have: languages, frameworks, database, servers, components, tests. A need with no use stays out.
- Give the rows `Lint`, `Format` and `Types` for each language. A language with a compiler needs no row `Types`. If the user wants no tool, the choice is `None`. `approach` refuses a list with no row `Lint` or `Format`.
- `Why` has a fact of the user, and the next option of the table. Never write a choice as a fact, for example "the dashboard will be React".
- A library that a manifest or `CLAUDE.md` names is a decision of the user. Its `Why` names the file, and you ask no question about it.
- Check each version in the package registry. Your memory is old.

If only one real approach exists, say so and why. If it also adds no library or server, run `TOOL approach <name> --none "<reason>"`. Do not ask.

## 6. Ask and record

Ask: "Which approach do you want?" Each option is one approach with its new parts. Add the option "Dig deeper" if fewer than 4 options exist: it starts `spec-analyst`, see `analyze.md`. If a part stays open, ask it in a second round.

A new project needs two rounds:

1. The approach, and one question for each main part with a real alternative: the language and framework of the server, the frontend, the database. Give 2 or 3 options, with your choice first.
2. The rest of the list, after you changed it for the answers of round 1: "Do you want these libraries?" Name each one in the question. In the same round, ask one question for each language about its lint, format and type tools. If the project has accounts, payments or private data, also offer Semgrep.

Then write the final list into the `Q:` text, as the table `| Need | Choice | Why |`. `approach` refuses a new project with no such table, and it refuses `--none`. After it, `next` gives the step for the folders: read the file on its `READ` line.

In a repository with code, `next` can give the step for missing lint, format or type tools. Read the file on its `READ` line.

Then record the table and the answer, and do what the command prints:

```
TOOL approach <name> - <<'ANSWER'
Q: <the table, and the recommendation>
A: <exact words of the user>
ANSWER
```

A question for other options is not an answer: read `options.md`. "You decide" is a yes to the recommendation. If the user selects a part that has no table and no research, research it first.

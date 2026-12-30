# Phase: the interview about the approach

Goal: the user selects how to build the change, with its new libraries and servers, before the design exists. `next` gives the brief only after the answer.

## 1. The goal, only in design-first

`next` says that the brief comes after `agree`. Read the request. Ask one round about the goal, the people, the success and the limits, only for what the request does not give. Then do step 3 "Agree" of `requirements.md`. The rule against technical topics does not apply here. If the user brought a technical design, each decision in it is a firm limit. In section 5, it is the first approach. Ask only about its gaps and its conflicts. Continue below.

## 2. A bugfix: is the fix critical?

Read `.flow/diagnosis.md`. The fix is critical if it changes one of these: a public interface, stored data, the owner of a state, a dependency, or more than one module.

- Not critical: run `TOOL approach <name> --none "local fix: <file and reason>"`. Do not ask the user. Do what it prints.
- Critical: do the steps below. The approaches are ways to fix the cause. One of them is the smallest fix that is safe.

**`NEW PROJECT` on the output of `next`:** read section 1 of the file on that line. It adds a library list to section 5 and a round to section 6.

**`RESTRUCTURE` on the output of `next`:** the user wants another structure of the code. That question comes after this one, and `next` gives its file. Do not show a structure as an approach here. If the request changes only the structure, run `TOOL approach <name> --none "only the structure changes"`, and do what it prints. Start the explorer `architecture` before the next step.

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

A route, an event, a job or an outside call needs a logger with fields. On a device, the log of the system is sufficient. If the app, its language and its framework have none, the logger is a need for `research`.

The `STACK` file has the rules and the index of the tables. Read only the tables of the platform. With no `STACK` line, no table exists: use `research` for each need. Do not search the web yourself.

If an explorer wrote a `**Missing:**` line whose gaps have no answer, read `companions.md`. `approach` needs an answer for each offer except `scans`.

## 4. Interview

Ask one round about the limits that decide between the approaches. Ask only what the files do not answer:

- What the team knows, where the app runs, its budget and its load.
- Each `PARKED` wish: a firm limit or a preference.
- Each decision record or technical decision that the request conflicts with, and which one applies.
- Each part with a sign: may the change replace it?

Record it with `TOOL log`. Do not open the requirements again. If an answer changes one, read `sync.md`.

## 5. Show the approaches

Sketch each approach that fits and is really different: another owner of the state, another boundary of the modules, or another way to run the work. Two names for one approach is one approach. Layered or Vertical slice is a design approach, and it has its own question.

Show them in the chat before you ask, as "Show the options" of `SKILL.md` says: one small diagram or call tree for each approach, then one table.

| Approach | How | New parts | Better when | Cost | Use |
|---|---|---|---|---|---|
| A: Job queue (recommended) | The route saves a job. A worker sends it | Celery with Redis | The request must not wait | One more server to run | <number, its source> |
| B: In the request | The route sends it | None | Few jobs | A slow answer, and no retry | The way of today, `src/mail.py:12` |

- The way of today is one approach, if it is possible. So is each solution that the request or a `PARKED` wish names.
- A new part comes from the table of the platform, or from `options.md`. If a source is `not checked`, say so.
- For an `ASKED` line, one approach must answer it.
- Name each server, broker and event log that somebody must run.
- For a part with signs, give its `file:line` and the callers. The choices are: keep it, use the new part only for this feature, or move everything now. If the change touches each caller, recommend to move everything. Else recommend the second one, and name the caller that stays.
- An approach that breaks a limit of the user has no row. Name it and the limit in one line below the table.
- Recommend one, with a fact of the user as the reason.

If the `SYSTEM` file already decides how to build this part, the reason is `system design: <the decision>`. If only one real approach exists, say so and why. If it also adds no library or server, run `TOOL approach <name> --none "<reason>"`. Do not ask.

## 6. Ask and record

Ask: "Which approach do you want?" Each option is one approach with its new parts. Add the option "Dig deeper" if the tool has space for it: it starts `spec-analyst`, see `analyze.md`. If a part stays open, ask it in a second round.

Then record the table and the answer, and do what the command prints:

```
TOOL approach <name> - <<'ANSWER'
Q: <the table, and the recommendation>
A: <exact words of the user>
ANSWER
```

A question for other options is not an answer: read `options.md`. "You decide" is a yes to the recommendation. If the user selects a part that has no table and no research, research it first.

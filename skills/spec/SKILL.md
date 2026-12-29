---
name: spec
description: Run a spec workflow from a request to tested code, with a gate after each artifact. Covers requirements-first, design-first, bugfix and quick specs in .specs/<name>/. Use when the user asks for a spec, or wants to plan a feature, a bug fix or a refactor of the project before code. Use also to continue, analyze, sync or run a spec.
argument-hint: new|continue|analyze|sync|run <name> | status
---

# spec

You and the user own the spec. You interview the user until both of you understand what to build, and you write each document. Subagents explore, analyze, implement and review. Files are the memory.

`TOOL` is `python3 <folder of this file>/scripts/spec.py`. Run it from the repository of the user.

## Select the command

| User wants | Do |
|---|---|
| A new spec | Steps below |
| `continue <name>` | `TOOL next <name>` |
| `run <name>` | `TOOL next <name>`. It must show the phase `execute` |
| `analyze <name>`, or "dig deeper" | Read `phases/analyze.md` |
| `sync <name>`, or an artifact changed | Read `phases/sync.md` |
| `status` | `TOOL status` |

## Start a new spec

Check the size first:

- **The request needs two or more specs, or its hosting, its load or its cost is open.** If `<folder of this file>/../spec-system/SKILL.md` exists, ask the user: a system design first (Recommended), or only the first part as one spec. On a yes, read that file and do it. If it does not exist, show how you would split the request into specs, the first one with one thin main flow, and ask which one to start. In each case, one spec has one part.
- **A file in `docs/system/` lists this work under Specs.** Add `--system <path>` to the command below. The request is the row of the list and the words of the user. If the status of the file is not `Approved`, ask the user first.

Then:

1. Select the workflow. If the user did not name one, recommend one and ask.
   - `bugfix`: the behavior is wrong today. It proves the bug and finds the cause before the first document.
   - `design-first`: the user brings a technical design, or wants to select the design before the requirements.
   - `quick`: a well-understood change of any size. You ask about the requirements, then about the approach. One gate comes after all three documents.
   - `requirements-first`: all other features.
   - If the repository has no source code yet, say so in this question. The user corrects you if it is wrong. On a yes, add `--new-project` to the command below. A bugfix never has it.
2. Select a name of two to four lowercase words with hyphens.
3. Give the exact request on standard input:

```
TOOL new <name> --workflow <workflow> [--new-project] [--system <path>] --request - <<'REQUEST'
<exact words of the user>
REQUEST
```

   A `RECOMMEND` line names a companion skill that is not installed. Tell the user one time, and continue.
4. If the request asks for options, such as "any approaches for this feature?" or "check for alternative options and recommend one", read `phases/options.md`.
5. If the request asks for another structure of a repository with code, run `TOOL restructure <name> "<exact words that ask for it>"`. Examples are "refactor this project", "change the folders" and "move to vertical slices". The question about the design approach then comes before the design. A clean-up inside one module is not such a request.

## Ask the user

Use the question tool of the harness for each interview round and each gate, for example `AskUserQuestion` in Claude Code, `ask_user` in Copilot or `request_user_input` in Codex.

- A round has 1 to 4 questions that do not depend on each other. A question that needs an open answer waits for the next round. If the tool takes fewer questions, send more calls.
- Each question stands alone, because the tool can hide the chat. Give the fact that it depends on, in one sentence.
- Give 2 options or more, up to the limit of the tool. Each label is a full answer. The user can always type another answer.
- Each question has your recommendation. Put that option first, and end its **label** with "(Recommended)", for example `15 minutes (Recommended)`. Its description gives the reason. The word in the description only is not sufficient.
- If the user can select more than one option, mark each one that you recommend. If you recommend none, the first option says so: `None of these (Recommended)`.
- Only two questions need no recommendation: a yes to a text or a gate, and what to change in it.
- Do not write the same questions in the chat. With no question tool, write the round in the chat with numbers and letters, then stop.
- Ask only for a decision of the user. Find each fact yourself, or start `spec-explorer`.
- Record each round with its exact answers: `TOOL log`. A selected label is the exact words of the user.
- An empty answer, a question or a conditional answer is not a yes.

## Show the options

This is for each choice of a library, a tool, an approach or a design approach. Show the options in the chat before you ask:

1. Show every option that fits, in one table. The way of today is one of them, if it is possible. So is each solution that the user or the request names.
2. Sort the rows by use, the most popular first. Give the number and its source, for example "24k stars, GitHub". If no source shows the use, put the best fit first and say so.
3. Mark one row "(recommended)". The reason is a fact of the user or of the repository. Popularity alone is not a reason.
4. Give the role of each source. The official docs decide what is correct. Repositories and blogs show what people use. Write `not checked` for a fact with no opened page.
5. An option that breaks a limit of the user has no row. Name it and the limit in one line below the table.

If the table has more rows than the question tool permits, give the tool your recommendation and the most popular ones. Say in the question that the user can type any other name of the table.

The tables of `tech-stack`, `design-approaches`, `design-patterns` and `database-design` are examples of this method, not a limit. Use `TOOL research` for a platform, a language or a need that they do not have. Do the same if a skill is not installed.

## Rules for each phase

- `next` prints the phase. Read only the file on its `READ` line, and do what it says.
- A `SYSTEM` line names the system design. Read it before you ask. Each decision in it is a firm limit of the user, and it closes the question: do not ask it again, and give no other option. If this spec must break one, stop. Show the conflict, the options and your recommendation. After a yes, change that document first, then continue here.
- The user can ask for options in any reply: "any approaches", "any better options", "check the alternatives", or the same in other words. Read `phases/options.md`, and do not answer from memory.
- The user can ask for another structure before the design is approved. If a gate is open, run `TOOL reject` first. Then run `TOOL restructure` and `TOOL next`. After the approval of the design, it is another spec.
- `TIMEOUT` says that a command reached its time limit, 15 minutes by default. It is not a failed attempt. If the command is only slow, run `TOOL set <name> time_limit <minutes>`, and run the command again.
- Do not edit `state.json` or the checkboxes. `TOOL` writes them.
- `.specs/<name>/` holds only the artifacts and the review reports in `reviews/`. The working files are in `.specs/<name>/.flow/`. `TOOL` deletes that folder after the user approves the review.
- The next session has only the files. So each answer, rule and choice goes into `interview.md` or a document.
- The prompt of a subagent is the line that `TOOL` printed for it, for example `BRIEF`, `TASK` or `CHAIN`. Add only the text that the phase file gives, and nothing else.
- Write each command in full. A shell variable for `TOOL` makes the harness ask for permission.
- Start each subagent by its name: `spec-explorer`, `spec-analyst`, `spec-implementer`, `spec-e2e`, `spec-reviewer`. Use the name exactly as your list of agents shows it. If the list shows `sdd:spec-explorer`, a name without the prefix fails. In Codex, set `agent_type` to the name.
- If a name exists with and without the prefix, use the name without it. `spec-setup` wrote that one.
- If the harness does not have the named subagent, stop. Tell the user to run the `spec-setup` skill.
- Only the user approves a gate. Show the output of `TOOL gate`, then ask.
- An approval does not end your turn. Run `TOOL next`, and do the phase that it prints in the same turn, up to its first question. Do not tell the user to type `continue`. Stop only if the user selected a new session, or if a phase file or `TOOL` says to stop.

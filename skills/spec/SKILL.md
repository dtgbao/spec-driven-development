---
name: spec
description: Run a spec workflow from a request to tested code, with a gate after each artifact. Covers requirements-first, design-first, bugfix and quick specs in .specs/<name>/. Use when the user asks for a spec, or wants to plan a feature or a bug fix before code. Use also to continue, analyze, sync or run a spec.
argument-hint: new|continue|analyze|sync|run <name> | status
---

# spec

You talk to the user and keep the gates. Subagents explore, write, implement and review. Files are the memory.

`TOOL` is `python3 <folder of this file>/scripts/spec.py`. Run it from the repository of the user.

## Select the command

| User wants | Do |
|---|---|
| A new spec | Steps below |
| `continue <name>` | `TOOL next <name>` |
| `run <name>` | `TOOL next <name>`. It must show the phase `execute` |
| `analyze <name>` | Read `phases/analyze.md` |
| `sync <name>`, or an artifact changed | Read `phases/sync.md` |
| `status` | `TOOL status` |

## Start a new spec

1. Select the workflow. If the user did not name one, recommend one and ask.
   - `bugfix`: the behavior is wrong today. It proves the bug and finds the cause before the first artifact.
   - `design-first`: the user brings a technical design. Ask for the level: `high` (systems) or `low` (code).
   - `quick`: a well-understood change of any size. The user trusts the output and does not need to iterate on the requirements or the design. You write the three artifacts, then one gate comes before the code.
   - `requirements-first`: all other features.
   - The level of the design is `low` in the other workflows. Do not ask. Give `--design-level high` only if the user wants a design of systems.
2. Select a name of two to four lowercase words with hyphens.
3. Give the exact request on standard input:

```
TOOL new <name> --workflow <workflow> [--design-level high|low] --request - <<'REQUEST'
<exact words of the user>
REQUEST
```

4. If the request asks for options, such as "any approaches for this feature?" or "check for alternative options and recommend one", read `phases/options.md`.

## Rules for each phase

- `next` prints the phase. Read only the file on its `READ` line, and do what it says.
- Do not read the artifacts, except to answer a question of the user at a gate or to write an ADR. Use the output of `TOOL` and the reports of the subagents.
- Before a design, `next` can ask for the stack. The user selects the new libraries and servers one time.
- The user can ask for options in any reply: "any approaches", "any other suggestions", "any better options", "check the alternatives", or the same in other words. Read `phases/options.md`, and do not answer from memory.
- Do not edit `state.json` or the checkboxes. `TOOL` writes them.
- `.specs/<name>/` holds only the artifacts and the review reports in `reviews/`. The working files are in `.specs/<name>/.flow/`. `TOOL` deletes that folder after the user approves the review.
- The prompt of a subagent is the line that `TOOL` printed for it, for example `BRIEF`, `TASK` or `CHAIN`. Add only the text that the phase file gives, and nothing else.
- Write each command in full. A shell variable for `TOOL` makes the harness ask for permission.
- Start each subagent by its name: `spec-explorer`, `spec-diagnoser`, `spec-author`, `spec-analyst`, `spec-implementer`, `spec-e2e`, `spec-reviewer`. Use the name exactly as your list of agents shows it. If the list shows `sdd:spec-author`, a name without the prefix fails. In Codex, set `agent_type` to the name.
- If a name exists with and without the prefix, use the name without it. `spec-setup` wrote that one.
- If the harness does not have the named subagent, stop. Tell the user to run the `spec-setup` skill.
- A gate ends your turn. Show the output of `TOOL gate`, with its `CONTINUE` line, and wait.
- Only the user approves. Silence, a question or a conditional answer is not a yes.

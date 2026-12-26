# Phase: the missing lint, format and type tools

Goal: the user says which missing tools the repository gets, before the design exists. `next` gives the brief only after the answer. This step runs one time for each gap: a "no" stays in `.specs/checks.json`.

A new project does not come here: its library list has the rows Lint, Format and Types.

## 1. Prepare

The output of `next` has one `CHECKS` line for each language, with the tools of today, and one `MISSING` line for each gap.

- A tool that exists stays. Never offer to replace it.
- The options for a gap are in the rows `Lint`, `Format` and `Types` of the platform tables, in the folder `stack/` next to the `STACK` file. Recommend the default.

## 2. Ask

Ask one question for each language with a gap: "This project has no <kind> for <language>. Do you want to add one?" Use one call of the question tool.

- Options: the default tools, one alternative with the fact that decides, and `No`.
- Say what a yes means: the first task of this plan adds the tools, a hook before each commit and a hook for the agent. Old files stay as they are.
- Say that a no is recorded, and that no later spec asks again.
- If the project has accounts, payments or private data, add one question about Semgrep.

Record each gap one time, and do what the command prints:

```
TOOL checks <name> --add "Python lint=Ruff" --add "Python format=Ruff" --no "Python types" - <<'ANSWER'
Q: <the tools that you offered, and the recommendation>
A: <exact words of the user>
ANSWER
```

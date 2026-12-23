# Phase: diagnose

Goal: one proof that the bug is real, and the cause. This phase has no gate. The user sees the cause at the gate of `bugfix.md`.

Use the cheapest proof. Stop at the first one that shows the symptom:

| Step | Proof | Who |
|---|---|---|
| 1 | A failing test, if the repository has tests | `spec-diagnoser` |
| 2 | A failing command: the CLI, `curl` or a script | `spec-diagnoser` |
| 3 | The running app | `spec-e2e`, with a `verify-<app>` skill |
| 4 | None. Ask the user | You |

1. If `.flow/repro/app.md` exists and its evidence folder has no `report.json`, an earlier run needs the app: go to "The app". Else start `spec-diagnoser` with the `BRIEF` line.
2. Read its report:
   - `done`: read `.flow/diagnosis.md`. Tell the user the proof and the cause in two lines. Run `TOOL next <name>` and continue. Do not ask for an approval.
   - `blocked` with `OPEN: app`: go to "The app".
   - `blocked` with `OPEN: user`: go to "The user".
   - `failed`: start it one more time with the `BRIEF` line and "Read the draft on the `OUT` line". After the second failure, show the last output of `CHECK` to the user and stop.

Do not look for the cause yourself, and do not change the code.

## The app

- If `TOOL next` printed a `REPRODUCE` line, start `spec-e2e` with that line. With more than one, use the line of the app that the case names.
  - `fail`, and `saw` is the symptom: the bug is real. Start `spec-diagnoser` with the `BRIEF` line and "The app shows the bug. Read `<EVIDENCE folder>/report.json`".
  - `pass`, or a different failure: go to "The user".
  - `blocked`: tell the user what they must do, and stop.
- If there is no `REPRODUCE` line, the repository has no `verify-<app>` skill. Tell the user that only the running app can show this bug, and that `/spec-setup verify` creates the skill. Stop.

## The user

No proof exists, so do not name a cause, do not offer a fix, and do not go to the next phase. A fix that you call a guess is also an offer.

1. Show the list `## Attempts` of `.flow/diagnosis.md`: each attempt and what it showed.
2. Ask for one of these, the one that helps most first:
   - Access to the place where the bug occurs.
   - A captured artifact with no secrets: a log, a request, a data file or a recording.
   - Permission to add temporary logs there.
3. Tell the user that the spec stays in this phase until one of these shows the bug. Stop.

After the answer, record it with `TOOL log`, run `TOOL next <name>`, and start `spec-diagnoser` with the `BRIEF` line and "Read the new answers".

If `CHECK` reports `LEFT` for a file that the user changed, ask the user. On a yes, run the `CHECK` command with `--allow <file>`.

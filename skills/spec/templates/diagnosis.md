# How to write diagnosis.md

`spec.py diagnosed` reads the labels and the headings, so they are exact.

```markdown
# Diagnosis: <name>

**Test command:** `<the command of each full suite>` (exit 0, 12 tests), or none
**Start:** `<command>` (only if the tests need a service)
**Tools:** lint `<command>`, format `<command>`, types `<command>`, or none
**Standards:** `<folder name of each topic of the coding-standards skill that has a kind of task and no glob>`, or none
**ADRs:** `<path of each decision record that the bug touches>`, or none
**Symptom:** <the exact wrong result that the user reported>
**Red command:** `<one command that fails because of the bug>`
**Red output:** `<text of its output that shows the symptom>`
**Test:** `<the new test file>`, or none
**Cause:** <one sentence> `<file:line>`
**Proof:** <the probe that made the red command pass, or the reading that only this cause explains>

## Steps

1. <exact input>
2. <exact action>
3. <wrong result>

## Hypotheses

| # | Cause | Prediction | Probe | Result |
|---|---|---|---|---|
| 1 | <cause> | <what a probe shows if this is the cause> | <the probe> | confirmed |
| 2 | <cause> | <prediction> | <probe> | false |
| 3 | <cause> | <prediction> | none | not tested |

## Attempts

- <test, command or app>: <what it showed>
```

## Rules

- `Test command`, `Start`, `Tools`, `Standards` and `ADRs` are for the later phases. Write one `Test command` line for each suite. Leave out `Test command` and `Start` if the brief has a `TEST` line.
- The topics of the standards are in `coding-standards/rules/_topics.md` of `.claude/skills/`, `.agents/skills/` or `.github/skills/`. A script selects the topics with globs, so name only the others that match the fix.
- `Red command` has all that it needs, for example `PYTHONPATH=src`. It runs from the root of the repository.
- `Red output` is short. It is the wrong value or the error of the symptom, not a line that each failure has.
- `Test` names only new files. `spec.py` moves them to `.flow/repro/` after the proof.
- A script that is not a test goes into `.flow/repro/`. `Test` is then `none`.
- If only the app shows the bug, `Red command` is `none`. Leave out `Red output`, and add a line `**App evidence:**` with the `EVIDENCE` folder in backticks.
- If the user continues with only a log or a recording, leave out `Red command`, `Red output` and `Test`. Add a line `**Log:**` with the path of the file in backticks.
- `Steps` has the smallest scenario that still fails.
- `Hypotheses` has each cause that you considered, the most probable first. `Result` is `confirmed`, `false` or `not tested`.
- `Attempts` is necessary only if the first test did not show the bug.
- Write `<REDACTED>` in place of each password, key or token.

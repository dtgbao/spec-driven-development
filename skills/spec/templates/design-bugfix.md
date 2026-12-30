# How to write design.md for a bugfix

`design.md` in this folder has the rules. This file changes its parts.

Use these `##` parts, with `---` between them: Overview, Bug Details, Root Cause, Fix Implementation, Testing Strategy, Correctness Properties. Leave out Architecture and Data Models, unless the fix changes them.

A bugfix has no `### Flows` and no part for a flow. Principles and the other rules of `design.md` name such parts. The result for Files, Call Tree, Implementation or User Interface goes into Fix Implementation. The result for Test Cases goes into Testing Strategy.

- `## Bug Details`: one sentence, then the defective code in a code block. A comment shows the value that goes wrong.
- `## Root Cause`: the confirmed cause of `diagnosis.md`: the line that is wrong, and why it is there. Use `git log -S` for the reason. Name each other cause that a probe proved false, in one line each. `diagnosis.md` is deleted at the end.
- `## Fix Implementation`: one sentence, then the fix as a `diff` block. The first lines name the file: `--- a/<path>` and `+++ b/<path>`. A comment gives the reason. `### Alternatives Considered` goes here. There is no `### Files`.
  - If the bug breaks a stated rule, the fix makes the code obey that rule. It is not sufficient that the symptom goes away.
  - If the fix changes the order of calls or saves, add `### Call Tree`.
  - Add the logs of `design.md` only on the path that the fix changes. If the bug left no sign, the fix adds the log that would have shown it.

In Testing Strategy, group the test cases as `### Exploration Tests` (they fail before the fix) and `### Preservation Tests` (they pass before and after it). The safety fact covers the unchanged behavior. App Verification is also a `###` part. The line above a list names its seam by its ID:

```markdown
## Testing Strategy

<One sentence: the test files and the suite that they extend. Then the setup that all cases share.>

### Seams

- **S1** (small): `<interface>`. Catches: <defects>. Misses: <defects>.

### Exploration Tests

Test the defect through `<interface>` (S1):

- **TC-1**: <Steps in plain words, with exact input> → <exact value or message> (1.1)

### Blast Radius

**Safety fact:** <one sentence that a test can prove>

**Proof:** TC-1

| Code | What can break |
|------|----------------|
| `src/x/report.py:10` | <One sentence> |
```

- The first exploration test is the red test of `diagnosis.md`. Its file is in `.flow/repro/`.
- If the brief has a `VERIFY` line and the bug has a visible effect, V1 is `Steps` of `diagnosis.md`.

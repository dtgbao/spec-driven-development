# How to write design.md for a bugfix

`design.md` in this folder has the rules. This file changes its parts.

Use these `##` parts, with `---` between them: Overview, Bug Details, Root Cause, Fix Implementation, Testing Strategy, Correctness Properties. Leave out Architecture, Components and Interfaces, Data Models and Error Handling, unless the fix changes them.

- `## Bug Details`: one sentence, then the defective code in a code block. A comment shows the value that goes wrong.
- `## Root Cause`: the confirmed cause of `diagnosis.md`: the line that is wrong, and why it is there. Use `git log -S` for the reason. Name each other cause that a probe proved false, in one line each. `diagnosis.md` is deleted at the end.
- `## Fix Implementation`: one sentence, then the fix as a `diff` block. The first lines name the file: `--- a/<path>` and `+++ b/<path>`. A comment gives the reason. `### Alternatives Considered` goes here. There is no File Changes.
  - If the bug breaks a stated rule, the fix makes the code obey that rule. It is not sufficient that the symptom goes away.

Group the test cases as `### Exploration Tests` (they fail before the fix) and `### Preservation Tests` (they pass before and after it). The safety fact covers the unchanged behavior.

- The first exploration test is the red test of `diagnosis.md`. Its file is in `.flow/repro/`.
- If the brief has a `VERIFY` line and the bug has a visible effect, V1 is `Steps` of `diagnosis.md`.

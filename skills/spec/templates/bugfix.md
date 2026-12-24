# How to write bugfix.md

Headings are exact, because the lint reads them.

```markdown
# Bugfix Requirements Document

## Introduction

<One or two sentences: the symptom and who sees it.>

### Reproduction Steps

1. <exact input>
2. <exact action>
3. <wrong result that you saw>

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN <condition>, THEN the system <wrong result>

### Expected Behavior (Correct)

2.1 WHEN <condition>, THEN the system SHALL <correct result>

### Unchanged Behavior (Regression Prevention)

3.1 WHEN <near condition>, THEN the system SHALL CONTINUE TO <result>
```

## Rules

- The Introduction gives the confirmed intent of intent.md in your own short words. Add a short list of limits only if the fix needs it.
- Keep the IDs `1.1`, `2.1` and `3.1` in the text. The headings here have no number, so a short list hides the ID.
- Take the reproduction steps from `Steps` of `diagnosis.md`. `spec.py` ran its red command, so do not reproduce the bug again.
- If the brief has no `diagnosis.md`, run the steps before you write them. If the bug does not occur, report `STATUS: blocked`.
- Each 1.x has a 2.x with the same condition.
- 2.x is only what changes. 3.x is only what is correct today. One behavior is never in the two groups.
- The criteria say what the system does. The cause of `diagnosis.md` goes into `design.md`.
- For 3.x, use the behaviors nearest to the defect: the two sides of the boundary, the callers, the error paths.
- Use exact values.

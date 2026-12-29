# Dig deeper with spec-analyst

`spec-analyst` runs only when the user asks. It has a fresh context, so it finds what you and the user missed.

1. Run `TOOL analyze <name>`. The phase selects the job. To select it yourself, add `--job requirements` or `--job approaches`.
2. Start `spec-analyst` with the `BRIEF` line.
3. Read the file on its `PATHS` line.

## Job `requirements`: conflicts, ambiguity, gaps and edge cases

1. If the report has `COUNTS: findings=0`, tell the user. Continue with the open question or gate.
2. Ask the user about the findings in rounds of at most 4, the largest effect first. The options are those of the finding. Use no technical words. Add the option "Leave it as it is".
3. Record each round with `TOOL log`. Then put the answers in the document:
   - No document exists yet: continue the interview. The answers are part of it.
   - The gate is open: `TOOL reject <name> --note "Apply the answers in interview.md to: <criterion IDs>"`, then `TOOL next <name>`.
   - The document is approved: change it, then read `sync.md`.

## Job `approaches`: other ways to build the change

1. Compare the report with the approaches that you showed. Combine two that are the same.
2. Show each one that fits in the form of `approach.md`, step 5. Say what is new, and say if your recommendation changed and why.
3. Ask and record as `approach.md`, step 6, says. If the gate of the design was open and the user selects another approach, then also run `TOOL reject <name> --note "<exact words>"` and `TOOL next <name>`.

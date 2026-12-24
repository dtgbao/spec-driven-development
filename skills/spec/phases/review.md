# Phase: review

The review has two axes. Spec: does the code do what the spec asks? Standards: does the code obey the documented standards of the repository? One `spec-reviewer` does each axis, each with a fresh context, so that one axis does not hide the other.

## 1. Run the review

1. `BASE` is the fixed point: the commit before the run. If the user named another fixed point, run `TOOL set <name> base_commit <ref>`. It writes the briefs again and prints the new `BRIEF` lines.
2. Start one `spec-reviewer` for each `BRIEF` line. Start both in one message, so that they run in parallel. The prompt of each is its `BRIEF` line, and nothing else.
3. When both return, run `TOOL gate <name>`.
   - `REWORK automatic`: a proven P0 or P1 finding opens its task once. Read `phases/execute.md` and run the waves. The next review then starts.
   - Two axes can find one bug. When two findings name the same lines, the report shows one finding with an `Also found by` line.
   - `FORM`: a report breaks the template. Give the lines to the `spec-reviewer` of that axis. If it cannot continue, start a new one with the `BRIEF` line and the `FORM` lines. Then run `gate` again.
   - `GATE review`: copy the lines between `REPORT START` and `REPORT END` into your message, with no change: the user reads this form in each review. Then give the `NOTES` of each axis, and the `APP VERIFIED` lines with the evidence paths. The `Proof` parts are for the chat only. The file has no proof.
4. Tell the user how to see the change: `git diff <BASE>`, and the new files of `git status`. The plugin makes no commit.
5. Stop. Ask for a decision on each finding: fix, won't fix with a reason, or fix later.

## 2. Record the decisions

Give the exact words of the user. Each finding needs one decision.

```
TOOL decide <name> --fix P1-1 --fix P2-1=4 --wontfix "P3-1=<reason>" --later P4-1 --quote "<exact words>"
```

- `--fix ID` adds an open step `Fix [R<n> <ID>] <title>` to the task of the finding in `tasks.md`, and opens that task. `ID=TASK` names another task.
- `--later ID` adds a line to `## Notes` of `tasks.md`.
- `--wontfix "ID=reason"` keeps the reason in the report file only.
- `reviews/review-<n>.md` in the spec folder keeps the report and each decision. It stays after the run.

If a fix changes a requirement or the design, read `phases/sync.md` after `decide`. The artifact changes first. A new review then runs after the tasks, with no `FIXED` question.

`CHANGED`: a plan file changed after its approval. Read `phases/sync.md`.

## 3. Fix

`decide` prints `NEXT execute`. Read `phases/execute.md`. One `spec-implementer` fixes all the open tasks, one after the other. Then the final task runs the full suite.

At `FIXED`, ask the user: another review, or finish.

- Another review: `TOOL review <name>`. Then start at section 1, step 2. The new report marks each new finding.
- Finish: `TOOL approve <name> --quote "<exact words>"`.

A change that no finding has: `TOOL reject <name> --note "<exact words>" --task <ID>`. Record the decision for each finding first.

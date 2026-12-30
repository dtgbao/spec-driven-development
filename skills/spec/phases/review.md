# Phase: review

The review has two axes. Spec: does the code do what the spec asks? Standards: does the code obey the documented standards of the repository, and is it safe? One `spec-reviewer` does each axis, each with a fresh context, so that one axis does not hide the other.

**The quality bar:** the change is ready to merge when no blocker is open. A blocker is a P0 or P1 finding with one of these reasons:

| Reason | Meaning |
|---|---|
| `flow` | A main flow of `Success Criteria` fails for a typical input, or a measured result is not reached |
| `data` | In normal use, a user loses data or sees the data of another user |
| `security` | A person can do or read what the spec does not permit |
| `build` | The app does not build or start, or a test fails |

Each other finding is later work. It does not stop the merge, and it needs no question.

| Finding | Result |
|---|---|
| One of the four reasons, also for an item in `Out of Scope` | Blocker |
| An item of `Out of Scope` that is not there | No finding |
| A result that nobody can measure yet, for example the use after one month | Later |
| A problem from before the change | Later |

## 1. Run the review

1. `BASE` is the fixed point: the commit before the run. If the user named another fixed point, run `TOOL set <name> base_commit <ref>`. It writes the briefs again and prints the new `BRIEF` lines.
2. Start one `spec-reviewer` for each `BRIEF` line. Start all in one message, so that they run in parallel. The prompt of each is its `BRIEF` line, and nothing else.
   - The first review is `full`, with two axes. The review after the fix of a blocker is a `check`: one axis, only the changed lines, only blockers.
3. When all return, run `TOOL gate <name>`.
   - `REWORK automatic`: a proven blocker opens its task once. Give the `SAY` line to the user before the fix starts, because a second report follows. If the fix changes a requirement or the design, ask the user before it starts. Then read `phases/execute.md` and run the waves.
   - `FORM`: a report breaks the template. Give the lines to the `spec-reviewer` of that axis. If it cannot continue, start a new one with the `BRIEF` line and the `FORM` lines. Then run `gate` again.
   - `GATE review`: do section 2.

## 2. Show the result

Your message has these parts, and no other text of the report:

1. The text after `SAY`, with its link unchanged. It also says "Not verified in the app" or "The bug was not reproduced", if that is so. The link opens the report: the findings, the proofs, the notes and the run of the app are all there.
2. One line with the command that shows the change: `git diff <BASE>`. The plugin makes no commit.
3. The question. Name a finding by its ID and title only.

| The gate prints | Ask |
|---|---|
| No `BLOCKER` line | "Finish, or another review?" Recommend `Finish`. Do not ask about a `LATER` line. The user can name one to fix now |
| A `BLOCKER` line | One decision for each blocker: fix (recommended), won't fix with a reason, or later. Say that a short check with a second report follows a fix |
| A `SAME KIND` line | An earlier fix did not close this kind of defect, so no more patches. The options are a general safe rule, a change of the design, or later. Write the exact rule in the option, for example "Keep the original for each PNG with color data" |

## 3. Record the decisions

Give the exact words of the user. Each blocker needs one decision. A finding with no decision goes to later work.

```
TOOL decide <name> --fix P1-1 --fix P2-1=4 --rule "P1-2=<rule>" --wontfix "P1-3=<reason>" --quote "<exact words>"
```

- `--fix ID` adds an open step `Fix [R<n> <ID>] <title>` to the task of the finding in `tasks.md`, and opens that task. `ID=TASK` names another task.
- `--rule "ID=rule"` is a fix that makes the code obey one rule for each case.
- `--later ID` moves a blocker to later work. The next review does not report a later finding again. Section 5 asks where these findings go.
- `--wontfix "ID=reason"` keeps the reason in the report file only.
- `reviews/review-<n>.md` in the spec folder keeps the report and each decision. It stays after the run.

If a fix changes a requirement or the design, say so in the question. Get a yes to that change first. Then read `phases/sync.md` after `decide`. The artifact changes first. A new full review then runs after the tasks.

`CHANGED`: a plan file changed after its approval. Read `phases/sync.md`.

## 4. Fix

`decide` prints `NEXT execute`. Give its `SAY` line to the user. Read `phases/execute.md`. One `spec-implementer` fixes all the open tasks, one after the other. Then the final task runs the full suite.

- After the fix of a blocker of the full review, `wave` starts the check: go to section 1, step 2.
- After each other fix, `wave` prints `FIXED`. Give the `SAY` line, and ask: finish, or another review.

## 5. Finish

- Finish: `TOOL approve <name> --quote "<exact words>"`. If the user wants no check of the fixes, this command also ends a check that did not run to its end.
- Another review: `TOOL review <name>`. It is a full review. Go to section 1, step 2.
- A change that no finding has: `TOOL reject <name> --note "<exact words>" --task <ID>`. Record the decision for each blocker first.

## 6. Record the later findings

After `DONE`, a `LATER` line says that the last report has later findings. Git can ignore `.specs/`, so ask where the team can read them. Name each finding by its ID and title, and let the user select the ones to record.

| Option | What you do on a yes |
|---|---|
| The issue tracker, if the repository has one | One issue for each selected finding, with the tool of that tracker |
| `docs/issue-<number>/findings.md` | For a request that comes from an issue |
| `docs/<feature-name>/findings.md` | For each other request |
| Nowhere | Nothing. The review report keeps them |

- Recommend the issue tracker if you have its tool, else the file.
- Before a security finding goes to a public tracker or a public repository, tell the user. Get a yes for that finding alone.
- Each entry has the title, the place `<path>:<line>`, the impact, the fix and the date. If the file exists, add to it.
- `tasks.md` gets no copy.

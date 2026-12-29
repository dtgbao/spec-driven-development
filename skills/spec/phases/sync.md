# Sync after an edit

Use this after a person or you changed an approved document. The later documents can now be wrong.

## 1. Find what changed

1. If the user asked for a change and the file does not have it yet, make the smallest edit that gives it. Keep all IDs.
2. Run `TOOL sync <name>`. `IN SYNC` means that there is nothing to do. Else it names the documents that changed and the later ones.
3. Run `TOOL next <name>`, and read the file on its `BRIEF` line. The `CHANGE` file has the differences.

## 2. Correct the later documents

Read each later document. Make the smallest change that the difference needs, or none. Ask before you write if a decision of the user is open.

## 3. One gate

Run `TOOL gate <name>`. It covers each document from the first changed one on. Do section 2 "Open the gate" of `write.md`, with these differences:

- Show the text after `DIFF` in a ` ```diff ` block, and the link of a `MORE` line. Do not write a summary in its place.
- Name each document on the `UNCHANGED` line. Its earlier approval stays.
- `NO CHANGE` means that each document has its approved text again. Run `TOOL next <name>`.

Then ask, as section 3 of `write.md` says.

## What happens to the tasks

- `TOOL` sets a completed task to pending only if its text, one of its criteria or one of its test cases changed.
- The final task and the `verify-app` task always run again. An open task keeps its note to correct.
- The next review is a new round.
- A bugfix keeps its diagnosis, because no command can fail after the fix. A different bug needs a new spec.

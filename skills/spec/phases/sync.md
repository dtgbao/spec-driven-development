# Sync after an edit

Use this after a person or you changed an approved document. The later documents can now be wrong.

1. If the user asked for a change and the file does not have it yet, make the smallest edit that gives it. Keep all IDs.
2. Run `TOOL sync <name>`. `IN SYNC` means that there is nothing to do.
3. Run `TOOL next <name>`.
   - For the document that changed, go directly to `TOOL gate <name>`. The user approves the edit.
   - For each later document, do what its `READ` file says. The `CHANGE` file of the brief has the differences. Make the smallest change, or none.
4. `gate` prints `NO CHANGE` if a document did not change. Its earlier approval stays. Else the gate opens, and the user approves the change.

After a sync, each document of a quick spec or a bugfix has its own gate.

`TOOL` sets a completed task to pending only if its text, one of its criteria or one of its test cases changed. The final task and the `verify-app` task always run again. An open task keeps its note to correct. The next review is a new round. A bugfix keeps its diagnosis, because no command can fail after the fix. A different bug needs a new spec.

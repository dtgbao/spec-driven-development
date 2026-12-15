# Phase: execute

Repeat until `TOOL wave` prints `ALL TASKS DONE`:

1. Run `TOOL wave <name>`. It checks the wave that ended and prints the next one. It runs the final task itself.
2. Start one `spec-implementer` for each `TASK` line, all in one message. The prompt is the `TASK` line only. Write no text between the waves. Wait for all of them.

If `TOOL wave` prints a problem, correct it and run it again:

- The same `TASK` line again: that task is not done. A report that says `done` is not proof. `TOOL` ran the tests, and its result is the fact. Start the implementer again.
- `UNDECLARED`: look at the difference of that file. If the task needs the file, run `TOOL allow <name> <task> <file> "<reason>"`. Else restore the file.
- `REGRESSION` or `NOT GREEN`: start `spec-implementer` with the `TASK` line of that task and the log path.
- `BLOCKED`: show the user the task, the failure lines and the log path. Give two options and a recommendation. Stop. After the answer, run `TOOL unblock <name> <task> --note "<exact words>"`.

After `ALL TASKS DONE`, read the file on the `READ` line. Do not stop for the user between the waves.

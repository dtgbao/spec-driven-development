# Phase: execute

Repeat until `TOOL wave` prints `ALL TASKS DONE`:

1. Run `TOOL wave <name>`. It checks the wave that ended and prints the next one. It runs the final task itself.
2. Start one subagent for each `TASK` line, all in one message. Use the agent that its `AGENT` part names: `spec-implementer`, or `spec-e2e` for an e2e task. The prompt is the `TASK` line only. Write no text between the waves. Wait for all of them.

If `TOOL wave` prints a problem, correct it and run it again:

- The same `TASK` line again: that task is not done. A report that says `done` is not proof. `TOOL` ran the tests, and its result is the fact. Start the implementer again.
- `UNDECLARED`: look at the difference of that file. If the task needs the file, run `TOOL allow <name> <task> <file> "<reason>"`. Else restore the file.
- `REGRESSION` or `NOT GREEN`: start `spec-implementer` with the `TASK` line of that task and the log path.
- `CHOOSE`: all required tasks passed. Ask the user the one question that the lines give, with its options and your recommendation. Stop. After the answer, run `TOOL optional <name> <choice> --quote "<exact words>"`, then `TOOL wave <name>`.
- `BLOCKED`: show the user the task, the failure lines and the log path. Give two options and a recommendation. Stop. After the answer, run `TOOL unblock <name> <task> --note "<exact words>"`.

After `ALL TASKS DONE`, read the file on the `READ` line. Do not stop for the user between the waves, except at `CHOOSE` and `BLOCKED`.

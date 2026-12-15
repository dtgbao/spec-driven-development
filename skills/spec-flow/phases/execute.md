# Phase: execute

Repeat until `TOOL wave` prints `ALL TASKS DONE`:

1. Run `TOOL wave <name>`. It checks the wave that ended and prints the next one. It runs the final task itself.
2. Start one subagent for each `TASK` line, all in one message. Use the agent that its `AGENT` part names: `spec-implementer`, or `spec-e2e` for an e2e task. The prompt is the `TASK` line only. A `CHAIN` line is one `spec-implementer` too, with the `CHAIN` line as its prompt. In serial and single mode, `wave` prints one `CHAIN` line for each batch. Write no text between the waves. Wait for all of them.

If `TOOL wave` prints a problem, correct it and run it again:

- The same `TASK` line again: that task is not done. A report that says `done` is not proof. `TOOL` ran the tests, and its result is the fact. Start the implementer again.
- The same `CHAIN` line again, or a shorter one: the chain stopped. Start one implementer with the new line. It starts at the first task that is not done.
- `UNDECLARED`: look at the difference of that file. If the task needs the file, run `TOOL allow <name> <task> <file> "<reason>"`. Else restore the file.
- `REGRESSION` with `SUSPECT` lines: a task of this wave broke the test of an older task. Start the agent of each `SUSPECT` line, with that line and the log path, and "Your change broke this test. Correct your files." Do not start the task of the `REGRESSION` line.
- `REGRESSION` with no `SUSPECT` line, or `NOT GREEN`: start `spec-implementer` with the `TASK` line of that task and the log path.
- `CHOOSE`: all required tasks passed. Ask the user the one question that the lines give, with its options and your recommendation. Stop. After the answer, run `TOOL optional <name> <choice> --quote "<exact words>"`, then `TOOL wave <name>`.
- `BLOCKED`: show the user the task, the failure lines and the log path. Give two options and a recommendation. Stop. After the answer, run `TOOL unblock <name> <task> --note "<exact words>"`.

After `ALL TASKS DONE`, read the file on the `READ` line. Do not stop for the user between the waves, except at `CHOOSE` and `BLOCKED`.

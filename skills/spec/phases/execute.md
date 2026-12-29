# Phase: execute

Repeat until `TOOL wave` prints `ALL TASKS DONE`:

1. Run `TOOL wave <name>`. It checks the wave that ended and prints the next one. It runs the final task itself.
2. Start one subagent for each `TASK` line, all in one message. Use the agent that its `AGENT` part names: `spec-implementer` writes code and tests, and `spec-e2e` drives the running app in a `verify-app` task. The prompt is the `TASK` line only. A `CHAIN` line is one `spec-implementer` too, with the `CHAIN` line as its prompt. In serial and single mode, `wave` prints one `CHAIN` line for each batch. Wait for all of them.
3. A `MAIN` line is a task for you, not for a subagent: it creates the verify skill of a new project. Read its extract, do its steps, and run its `GREEN` command. Then run `TOOL wave <name>`.

If `TOOL wave` prints a problem, correct it and run it again:

- The same `TASK` line again: that task is not done. A report that says `done` is not proof. `TOOL` ran the tests, and its result is the fact. Start the agent of that line again.
- The same `CHAIN` line again, or a shorter one: the chain stopped. Start one implementer with the new line. It starts at the first task that is not done.
- `UNDECLARED`: look at the difference of that file. If the task needs the file, run `TOOL allow <name> <task> <file> "<reason>"`. Else restore the file.
- `REGRESSION` with `SUSPECT` lines: a task of this wave broke the test of an older task. Start the agent of each `SUSPECT` line, with that line and the log path, and "Your change broke this test. Correct your files." Do not start the task of the `REGRESSION` line.
- `REGRESSION` with no `SUSPECT` line, or `NOT GREEN`: start the agent that the `TASK` line of that task names, with that line and the log path.
- `VERIFY FAILED`, in the report of `spec-e2e` or from `TOOL wave`: `TOOL` opened the task that owns the failed case. `TOOL wave <name>` prints that task, then the full suite and the `verify-app` task run again. Do not ask the user and do not correct the code yourself.
- `NOT GREEN` for the final task with a lint, format or type finding: start `spec-implementer` with the `TASK` line of the task that owns the file, the log path, and "Correct these findings. Do not turn off a rule and do not change the settings." If no other task owns the file, use the `TASK` line of the final task.
- `UNDECLARED` for a `verify-app` task: the app changed files of the repository. Restore them. Then run `TOOL wave <name>`: it records the report.
- `NOT GREEN` for the task of a `MAIN` line: correct the skill, and run its command again. It costs no attempt.
- `NOT VERIFIED`: the report is not complete. Start `spec-e2e` again with its `TASK` line, and give it the problem lines.
- `TIMEOUT`: a command reached its time limit. It is not an attempt. If the command is only slow, run `TOOL set <name> time_limit <minutes>`. Else start the agent of that task again, with the log path.
- `NEW SKILL`: a `verify-<app>` skill came after the design, so its app needs a check. Read the skill. Add its flows to the design and to a `verify-app` task, as the line says. Then read `sync.md`: the user approves the change.
- `BLOCKED`: show the user the task, the failure lines and the log path. For a `verify-app` task, say what the user must do, for example start a simulator or log in. Never offer to skip the check of the app. Only if the user asks for it in their own words, run `TOOL skip-app <name> --quote "<exact words>"`: the report then says "not verified in the app". Give two options and a recommendation. Stop. After the answer, run `TOOL unblock <name> <task> --note "<exact words>"`.

After `ALL TASKS DONE`, read the file on the `READ` line. Do not stop for the user between the waves, except at `NEW SKILL` and `BLOCKED`.

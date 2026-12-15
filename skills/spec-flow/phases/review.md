# Phase: review

1. Start `spec-reviewer` with the `BRIEF` line.
2. Run `TOOL gate <name>`.
   - `REWORK`: read `phases/execute.md` and run the waves again. Then start at step 1.
   - `GATE review`: show the user the output, with each `FINDING`, `DEVIATION` and `NOTE` line.
3. Tell the user how to see the change: `git diff <BASE>`, and the new files of `git status`. The plugin makes no commit.
4. Stop.

After the answer:

- Yes: `TOOL approve <name> --quote "<exact words>"`.
- A change to the code: `TOOL reject <name> --note "<exact words>"`, then `TOOL next <name>`. It opens each task that has a finding, and gives the findings to the implementer. To open other tasks, add `--task <ID>` for each one, in the same command.
- A change to the behavior: the artifact must change first. Read `phases/sync.md`.

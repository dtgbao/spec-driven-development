# Phase: quick

You write the three artifacts yourself. No subagent writes them, and one gate comes after all three.

1. Read the file on the `BRIEF` line. Then read its `RULES` file, and do the steps of that file. Its rules apply to you. If the brief has an `OPTIONS` line, obey the practices of each option that the user selected.
2. Write only from the files of the brief and from the code. Do not use the facts of the conversation. A later session has only the files.
3. Run the `LINT` command after each file. Correct each error before you write the next file.
4. If a decision belongs to the user, ask one question in each turn, with your recommended answer. For a difference between the intent and the code, show both values and the `file:line`. Record the answer with `TOOL log`. Then change the files.
5. Read `artifact.md` in this folder, and do its steps from step 3. Where it says "start `spec-author`", do the work yourself. For a change, read the `FEEDBACK` file that `TOOL next` prints in the new brief.

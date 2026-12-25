# The user asks for options

The user asks for other ways to build something. Examples: "Any approaches for this feature?", "Any other suggestions for this?", "Any better options to do this?", "What is the best way to do this?". An instruction counts too: "`new <issue>`, check for alternative options and your recommended option". So does the same in other words, or in another language.

Such words are not a yes, not a no and not a change. Do not answer from memory.

## In the request of a new spec

The limits of the user decide the options, and the interview finds them. So the answer comes with the stack question, before the design.

1. Record the question directly after `TOOL new`:

   ```
   TOOL asked <name> - <<'WORDS'
   <exact words of the user that ask for options>
   WORDS
   ```

2. Tell the user in one line when the options come. Then continue with the interview.
3. If the request or its issue names a solution, that solution is one option. The interview still finds the problem that it solves.

## In a later reply

Answer in the same turn.

1. Name the need in a few words, with its platform. If you cannot tell which part the user means, ask.
2. Find how the repository does it today: `exploration.md`, and each ADR that it names. Read the limits in `intent.md` and `interview.md`.
3. Find the row of the need in the tables: read `../principles/stack.md`, then the table of the platform in `../principles/stack/`.
4. Research it if there is no table or no row, if the need is an approach and not a library, or if the user already saw the options of the row:

   ```
   TOOL research <name> "<need, with its platform>"
   ```

   Start `spec-explorer` with the `BRIEF` line that it prints. When it returns, read the part of the need in `.flow/options.md`. Do not search yourself.
5. Show two or three options in one table, never more, with the way of today as one of them. A solution that the request or its issue names is one too:

   | Option | Better when | Cost | Source |
   |---|---|---|---|
   | Handmade queue (today) | Few jobs, and a lost job is not a problem | No retry | `src/queue.py:12` |
   | Celery with Redis | A job needs a retry or a schedule | One more server to run | The stack table for Python |

   An option that breaks a limit of the user gets no row. Write it in one line below the table with its limit: "Left out: Asynq, because it needs a second server". If a source is `not checked`, say so in that row.
6. Recommend one, with a fact of the user as the reason. If the way of today is the best one, say so.
7. Ask one question: "Which one do you want?" If a gate or another question was open, say that it stays open. Then stop.

After the answer, record the table and the exact words:

| The spec is | Do |
|---|---|
| Before the stack question | `TOOL log`. The stack question then shows the choice as "your choice" |
| At the stack question | Change the row, and record the full answer with `TOOL stack` |
| At the gate of the design or of a quick spec | No change: ask for the approval again. A change: record it with `TOOL stack`, then `TOOL reject` with the exact words, then `TOOL next` |
| After the approval of the design | No change: `TOOL log`, then continue. A change: record it with `TOOL stack`, then read `sync.md`, because the design changes first |

# Phase: the stack question

Goal: the user selects each new library and server before the design exists. `next` gives the brief only after the answer.

1. Read the files on the `IN` line and the `STACK` file. The line `**Stack:**` of `exploration.md` has what the repository uses today, and `## Signs` has each part that no longer fits.
2. List each need of the change that nothing in the repository covers, each part with a sign, and each part that the user asked about:
   - A new app: each need of the request, for example routes, stored data, the components of the screen, the data of the server.
   - An existing app: a need that the change adds, for example the first slow job.
   - A part with a sign that the change touches. An answer of the interview can show a sign too. A later feature counts only if the request, an answer or a roadmap file names it.
   - An `ASKED` line that `next` printed: the user asked for options for this part. It needs no gap and no sign. An approach is a need too, for example "how a large file reaches the processor". `--none` is not possible.
3. If the list is empty, run `TOOL stack <name> --none "<reason>"`. Do not ask the user. Then do what it prints.
4. Read the table of each platform on your list, in the folder `stack/` next to the `STACK` file. For each need with no table or no row, and for each approach, research it:

   ```
   TOOL research <name> "<need, with its platform>" "<need>"
   ```

   Start `spec-explorer` with the `BRIEF` line that it prints. When it returns, read `.flow/options.md`. Use one command for all needs, and do not search yourself.
5. Show one table, with one row for each need:

   | Need | Recommendation | Alternative | Reason and cost |
   |---|---|---|---|
   | One slow job: the video | Celery with Redis | Taskiq | The request must not wait. One more server to run |

   - Take the default from the table of the platform, or the recommendation from `options.md`. If a stated limit removes it, recommend the next option and name the limit.
   - The reason uses a fact of the user: the team, the size, the budget or the host.
   - If the user already named a part, write it as the recommendation, with "your choice" as the reason. If that covers each need, go to step 7 and record the words of the request or the interview.
   - A server is a cost: name each broker, workflow server and event log that somebody must run.
   - If the source of a row is `not checked`, say so in that row.
   - For an `ASKED` part, show two or three options below the table, as step 5 of `options.md` says. The way of today is one of them, and a solution that the request names is one too. Recommend one.
   - An option that breaks a limit of the user gets no row. Name it and the limit in one line below the table.
   - For a part with signs, name the signs with their `file:line`. Then give its three choices below the table, each with its cost:
     1. Keep the present part.
     2. Use the new part for this feature. The old code moves in a later spec, and two parts run until then.
     3. Move everything now, and delete the old part.

     The callers of the old part decide what you recommend. `## Signs` has them. If the change touches each caller, recommend the third: the second leaves code that nothing uses. If another caller stays, recommend the second, and name that caller.
6. Ask one question: "Do you want this stack? Answer yes, or tell me what to change." Then stop.
7. Record the table and the answer. Then do what the command prints:

```
TOOL stack <name> - <<'ANSWER'
Q: <the table, and the choices>
A: <exact words of the user>
ANSWER
```

A question for other options is not an answer: read `options.md`. "You decide" is a yes to the recommendations. If the answer changes only a part, the other rows are a yes. If you cannot tell which part the user means, ask one more time. If the user selects a part that has no table and no research, research it before the design starts.

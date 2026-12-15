# Phase: intake

Goal: you and the user have one understanding before an artifact exists.

## 1. Explore

Start `spec-explorer` with the `BRIEF` line. When it returns, read `exploration.md`. It is short. Do not ask what it answers.

## 2. Interview

Ask one question in each turn, as text, then stop. Ask only what the code, its history and the request do not answer.

Each turn has this form:

```
HYPOTHESIS: <what the user wants and why, one or two sentences>
CONFIDENCE: <n>% - <what you do not know yet>

Q: <one question>
GUESS: <your answer and the reason>
```

- Until you know why the user wants this, ask an open question. Leave out `GUESS`, because a guess steers the answer.
- After you know the reason, give a `GUESS` with each question.
- Ask first what changes the result most: the reason, the success measure, the limits, the failure cases.
- If an answer names a solution, ask which problem it solves.
- If an answer conflicts with the code or with an earlier answer, show the conflict and ask.

Record each answer:

```
TOOL log <name> - <<'ANSWER'
Q: <your question>
A: <exact words of the user>
ANSWER
```

The interview is complete when you can predict the answers to your next three questions. If the request and the code already give all six fields below, go to step 3 with no question.

## 3. Restate

Write `.specs/<name>/.flow/intent.md`, one list item for each field:

```
- **Outcome:** …
- **User:** …
- **Why now:** …
- **Success:** <a result that a test can measure>
- **Constraint:** …
- **Out of scope:** …
```

Use the words of the user. If you do not know a field, ask. Do not invent it.

## 4. Gate

1. Run `TOOL gate <name>`.
2. Show the six fields and the `CONTINUE` line. Ask: "Is this correct? Answer yes, or tell me what to change."
3. Stop.

On an explicit yes, run `TOOL approve <name> --quote "<exact words>"`. Then run `TOOL next <name>`.
On a correction, change `intent.md`, run the gate again, and ask again.

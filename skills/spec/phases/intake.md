# Phase: intake

Goal: you and the user have one understanding before an artifact exists.

## 1. Explore

Start `spec-explorer` with the `BRIEF` line. When it returns, read `exploration.md`. It is short. Do not ask what it answers.

Then make a list of each decision in `## Why it is so` that the request conflicts with. An Accepted ADR is such a decision, also if no code uses it yet. Keep the list until the gate.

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
- For each decision on your conflict list, show the decision, its reason and its commit or ADR, and ask which one applies. Ask one conflict in each turn, as soon as you know why the user wants the change. Do this also when the user did not ask about it. An answer to one conflict does not close another: ask each one before the gate.
- If the code already gives a rule for a case, such as the error for an unknown id, do not ask. Use the rule of the code, and list it at the gate.
- What you infer from an answer is a guess, not an answer. Ask it if another choice changes what the caller gives or gets, who decides, or a limit. Example: "one office works in euros, another in dollars" does not say who selects the currency of an invoice.
- Do not decide how to build the change, for example a new field, a new table or a library. A line of `## Signs` is for the stack question after this phase, so do not ask about it here. Do not write it into a field or list it at the gate. The design phase decides it. If the user asks for options, read `options.md`.

Record each answer:

```
TOOL log <name> - <<'ANSWER'
Q: <your question>
A: <exact words of the user>
ANSWER
```

Before step 3, go through these topics. For each topic that the request touches, find the answer of the user or the rule of the code. If there is none, ask.

- **Scope:** which items the first version includes. Name the possible items in the question. "Export to several formats" does not say which formats.
- **Who decides:** a setting, the caller or the user.
- **Size:** the largest input, the smallest input and an empty input.
- **Outside system:** what the user or the caller gets if it still fails after the last try, and if something else takes its place.
- **Repeat:** the same input or action a second time.
- **Result:** what the user or the caller gets back.
- **Stack**, if the repository is empty or the change needs a new service: what the team knows, where the app runs and its budget, the load, and a library or a service that the user wants or refuses. Do not select it here.
- **Platform:** only if the request needs a new app on a phone or a desktop, and neither the request nor the code names its platform. Name the choices in the question: native, Flutter or React Native for a phone, and native, Electron or Tauri for a desktop. Your guess uses the languages that the team knows, the systems that the app must support, and the functions of the device.
- **Bug**, in the bugfix workflow: the exact wrong result, the correct result, and where and since when it occurs. A cause that you see in the code is a guess. The `diagnose` phase proves it.

Two things do not close a topic:

- A rule of the code that states only a part of it. A rule about retries does not say what occurs after the last try.
- A fact in your `HYPOTHESIS` or `GUESS` that your question did not ask about.

The interview is complete when you asked each conflict on your list, each topic above is closed, you know each of the six fields below, and you can predict the answers to your next three questions. If the request and the code already give all six fields below and close each topic, go to step 3 with no question.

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

Use the words of the user. If you do not know a field, go back to step 2 and ask. Do not write a guess, an assumption or a "to confirm" note into a field. If the user tells you to decide, write your choice into the field as a plain fact. For a success measure, select the weakest one that satisfies the words of the user. It says what stays the same for a caller or a user, not which files a later change can touch. Write each rule that you took from the code as a plain fact too.

The next session reads the files, not this conversation. A rule that is only in the gate message is lost, and that session asks the user again. So before the gate, check that a field has each of these:

- Each rule that you told the user in the interview, for example what a call gives back, or which refusal comes first.
- The answer to each point of `## Not answered by the code` in `exploration.md`.
- Each ADR that the user no longer wants, with its number: "Replaces ADR-0002: <the new rule>". Do not change the ADR file.

In the gate message, list the rules and choices of the fields under their source. List nothing that no field has:

- **From the code:** the rule and its file.
- **You told me to decide:** only an answer in `interview.md` that gives you that choice.

A choice with neither source is a guess: go back to step 2 and ask.

## 4. Gate

1. Run `TOOL gate <name>`.
2. Copy the six fields and the `CONTINUE` line into your message. The user does not see the output of `TOOL`. Ask: "Is this correct? Answer yes, or tell me what to change."
3. Stop.

"Sounds good" and "whatever you think" are not an explicit yes: ask one more time.
On an explicit yes, run `TOOL approve <name> --quote "<exact words>"`. Then run `TOOL next <name>`.
On a correction, change `intent.md`, run the gate again, and ask again.

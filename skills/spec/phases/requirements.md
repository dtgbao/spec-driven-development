# Phase: the interview about the requirements

Goal: you and the user agree on what the change must do for people, and why. How to build it comes later.

**No technical topic.** Do not name a library, a table, a class, a route, a file or a way to build something. Say a rule of the code in words of the domain: "a loan is 14 days", not `LOAN_DAYS`. If the user gives a technical wish, such as "use Postgres", keep it and continue:

```
TOOL park <name> "<exact words of the wish>"
```

A wish for another structure of the code, such as "use DDD", is not parked in a repository with code. Record it with `TOOL restructure <name> "<exact words of the wish>"`.

If a wish hides a need, ask for the need. "Use a queue" can mean "the user must not wait".

## 1. Explore

Start 1 to 3 `spec-explorer`, all in one message. Each one gets one `BRIEF` line of this command:

```
TOOL explore <name> behavior history "domain: <question>"
```

| Focus | Use it when |
|---|---|
| `behavior` | The repository has code. It finds what people see today, the rules, the limits, the test commands and the commands for lint, format and types |
| `history` | The request can change a rule that exists. It finds the reasons and the decision records |
| `domain` | The rules of the domain are not known to you or the user. It searches the web for one question |

Use no explorer only if the repository has no code and no question about the domain is open.

Read each file in `.flow/exploration/`. Do not ask what it answers. List each decision of `## Why it is so` that the request conflicts with.

If `next` printed an `OFFERS` line, or an explorer wrote a `**Missing:**` line, read `companions.md` now. Read it also if the project has accounts, payments, private data or a CI file, because it has the offer `scans`. Its questions go into the rounds below. `agree` needs an answer for each offer except `scans`.

## 2. Interview

Work in rounds. A round has each question that you can ask now. The answers open the next questions.

Close each topic below that the request touches. A topic is closed by the request, by an answer or by a rule of the code. Ask first what changes the result most.

Leave out a topic that the request does not touch. Name the topics that you left out in step 3, so that the user can open one.

- **Goal:** the problem behind the request, and the result that the user wants. If the request names only a solution, ask this in round 1.
- **People and flows:** who uses it, where each flow starts, its steps and its end.
- **Scope:** which items the first version includes, and which are out of scope. Name the possible items in the question. The review moves an item that is out of scope to later work.
- **Success criteria:** the main flows that must work before the first use, and the typical inputs. Add a result to measure if the user has one. For an input, ask which kinds, which sizes and from which source. Ask for example files. The review stops the merge only for a defect in this list, a loss of data, a security weakness or a broken build.
- **Constraints of the business:** time, law, money, privacy, who can see or do what.
- **Misuse:** only if the change touches accounts, money, private data or files from people. Ask what a person with bad intent must not get, in words of the domain: "Can a member see the loans of another member?" Think of a stranger, another user and a user who loses a right. Each answer becomes a criterion.
- **Who decides:** a setting, the caller or the user.
- **Size:** the largest, the smallest and an empty input.
- **Errors:** what a person sees for a wrong input, an unknown item, or a failure after the last try.
- **Edges:** the same action a second time, two people at the same time, before, on and after a limit.
- **Platform:** only for a new app: web, phone or desktop, and its systems.
- **Conflicts:** each decision on your list. Show the decision and its reason, and ask which one applies.

Rules:

- If the code already gives a rule for a case, use it and do not ask. List it in step 3. Do the same for each number and limit of the `SYSTEM` file.
- If an answer conflicts with the code or an earlier answer, show both values and ask.
- What you infer from an answer is a guess. Ask it if another choice changes what a person gets.
- A rule of the code that states only a part of a topic does not close it. Neither does a fact that your question did not ask about.

Record each round:

```
TOOL log <name> - <<'ANSWERS'
Q: <question>
A: <exact words of the user>
Q: <question>
A: <exact words of the user>
ANSWERS
```

The interview is complete when each touched topic is closed, and you can predict the answers to your next three questions.

## 3. Agree

Write your understanding in the chat, in the words of the user:

```
- **Outcome:** …
- **User:** …
- **Why now:** …
- **Success criteria:** <the main flows>, with <the typical inputs>, and <the result to measure, if there is one>
- **Constraint:** …
- **Out of scope:** <what the user decided not to build, or "nothing">
```

- A field has no guess and no "to confirm" note. If you do not know a field, go back to step 2.
- Below the fields, list each rule that you took from the code, and each choice that the user gave to you.
- Then name the topics that you left out, in one line.

Ask one question: "Is this correct?" with the options "Yes, write it" and "Change something". On a change, correct the text and ask again. On an explicit yes, record the fields and the two lists. Then do what the command prints:

```
TOOL agree <name> --quote "<exact words>" - <<'TEXT'
<the fields, the rules and the choices>
TEXT
```

If the user asks for options here, read `options.md`. If they want a deeper check of the requirements, read `analyze.md`.

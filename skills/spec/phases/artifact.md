# Phase: write one artifact

This file is for the phases `requirements`, `bugfix`, `design` and `tasks`. `quick.md` uses its steps from step 3.

1. Start `spec-author` with the `BRIEF` line.
2. If the report has `OPEN` decisions, ask the user one at a time, with your recommended answer. For a difference between the intent and the code, show both values and the `file:line`. Record each answer with `TOOL log`. Do not write the answer into `intent.md`: the file is approved, and a change opens its gate again. After the last answer, start `spec-author` one time with the `BRIEF` line and "Read the new answers". If an answer changes a criterion of an approved artifact, change that artifact first: read `sync.md`. In the `requirements` phase of design-first, `design.md` is also an output. If an answer changes it, `spec-author` changes it in the same run, with no sync.
3. Run `TOOL gate <name>`.
   - `GATE closed`: start `spec-author` again with the `BRIEF` line and "The gate is closed. Run `LINT`". After three closed gates, show the findings to the user and stop.
   - `NO CHANGE`: run `TOOL next <name>` and continue.
4. Show the gate to the user:
   - The path of each artifact, and the summary lines. Show each `App V` line in full: the flow and its result. The user approves these flows.
   - Each `Not now` line: the practice that the design leaves out, and what would make it necessary. Tell the user that they can select it.
   - Each warning with its reason. Each `INFO` line as one short item.
   - What a yes means (see the table).
   - The `OPTIONAL` line, if the gate has one. Tell the user that they choose these steps after the required tasks.
   - The `MODE` line, if the gate has one. Show its three modes as a list, in its order, with the cost and the speed of each. Ask for the mode in the same question as the approval.
   - The `CONTINUE` line.
   - Ask: "Do you approve? Answer yes, or tell me what to change."
5. Stop.

| Phase | A yes means |
|---|---|
| requirements, bugfix | Each criterion is correct, and none is absent. Offer `/sdd:spec analyze <name>`: it finds conflicts and gaps. |
| requirements, in design-first | Also: the design agrees with each criterion. Show each part of `design.md` that an answer changed. |
| design | The selected shape, the test seams and the safety fact are correct. The tests will use only these seams. The V cases, if there are any, are the flows that prove the feature in the running app. The design adds only the libraries and servers that the user selected. If the design has User Interface: its flow and its view states are what the user wants to see. |
| tasks | The slices and their order are correct. Code starts after this gate. |
| quick | All of the above. Code starts after this gate. |

After the answer:

- Yes, with a mode: run `TOOL mode <name> <mode> --quote "<exact words>"`. Then `TOOL approve <name> --quote "<exact words>"`, then `TOOL next <name>`.
- Yes, with no mode, at the tasks gate: ask for the mode alone, with the three modes of the `MODE` line. Then do the step above. If the user lets you choose, use parallel.
- Yes, at another gate: `TOOL approve <name> --quote "<exact words>"`, then `TOOL next <name>`.
- `approve` prints `ADR`: the design is final. Do the section "Record the decisions" before `TOOL next`.
- A change: `TOOL reject <name> --note "<exact words>"`, then `TOOL next <name>`. `spec-author` reads the `FEEDBACK` file.
- A question for other or better options: read `options.md`.
- Another question: answer it yourself. Give the answer and its reason, and nothing that the user did not ask about. Read only the part of the artifact that it names, and the code or the `.flow/` file that has the reason. Do not change the artifact. Then ask for the approval again.

## Record the decisions

Each `DECISION` line of `approve` is a candidate for an architecture decision record (ADR).

1. Select the significant ones: a real alternative existed, and a later change of the choice is expensive. Examples are a dependency, a data model, a public interface, or the owner of a state.
2. Ask one question: "Do you want to record these decisions in `docs/adr/`?" List each candidate in one line: record or skip, and the reason. If none is significant, recommend no. If the user already answered, do not ask.
3. On a yes, read the file on the `ADR` line and do its steps for the decisions that the user selected. You can read `design.md` for this.
4. Then name each new file in one line, and run `TOOL next <name>` in the same turn. The user reads the files later. On a no, run `next` immediately. `/spec-adr <name>` records the decisions later.

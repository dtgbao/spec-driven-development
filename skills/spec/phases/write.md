# Phase: write the documents

You write the documents yourself. The phase `plan` has three documents and one gate. Each other phase has one. After an edit of an approved document, the phase is `sync`: its file is `sync.md`.

## 1. Write

1. Read the file on the `BRIEF` line. Then read its `RULES` file, and do its steps. Read a file again only if you do not have it in this session.
2. Write each fact of the conversation into the document or `interview.md`. A later session has only the files.
3. Ask before you write, not after. If a decision of the user is open, ask one round, and record it with `TOOL log`. For a difference between the agreed understanding and the code, show both values.
   - `requirements` in design-first: get the criteria from `design.md`. Ask only about gaps of the business. Then do the check in the template: each defect of the design is a question.
   - `tasks`: there is no interview. Write it at once.
   - A `DESIGN_APPROACH` line: the user selected the design approach and the tree in `ANSWERS`. Put each file and each rule where they say. For `design.md`, first read the file of the selected option in full, with its code. For a server, also read the code of the backend overview. For another folder, ask, and record the full round again with `TOOL project`.
4. If an answer changes an approved document, change that document first: read `sync.md`.

## 2. Open the gate

Run `TOOL gate <name>`.

- `GATE closed`: correct each error and run it again. After three closed gates, show the findings to the user and stop.
- `NO CHANGE`: run `TOOL next <name>` and continue.

Show the gate to the user:

- The links of the `LINK` line, copied with no change. Do not copy a part of a document into the chat.
- The summary lines, with the `Design approach` lines first. Show each `App V` line in full: the flow and its result. The user approves these flows.
- Each `BASELINE` line that is not `exit=0`, and each `PARKED` line.
- `No data changes`, if the gate prints it.
- Each `Not now` line: the practice that the design leaves out, and what would make it necessary.
- The `Only an app flow proves` line: these criteria have no test, so only the running app proves them.
- The `New folders outside the selected tree` line. Give the reason for each folder. The user can refuse one.
- What a yes means (see the table).
- The `NOT REPRODUCED` line in full: the fix has no proof that the bug is real.
- The `TOOLS` line: no explorer looked for the lint, format and type commands. Find them, write the `**Tools:**` line into `.flow/exploration/behavior.md`, and run `gate` again.
- The `CONTINUE` line.

| Phase | A yes means |
|---|---|
| requirements | Each criterion is correct, and none is absent. |
| requirements, in design-first | Also: the design agrees with each criterion. You checked your own design, so recommend `Dig deeper`. |
| design | The `Flow` lines, if there are any, are all the flows of the change. Each one follows the design approach. The selected shape, the test seams and the safety fact are correct. The tests will use only these seams. The V cases, if there are any, are the flows that prove the feature in the running app. If the design has a User Interface: each screen, and what it shows in each wait and failure, are what the user wants to see. |
| tasks | The slices and their order are correct. Code starts after this gate. |
| plan | All of the above, and for a bugfix also the `CAUSE`. Code starts after this gate. |

## 3. Ask

Ask one round:

1. "Do you approve `<files>`?" Options: `Approve`, `Change something`, and `Dig deeper` if the gate has an `OPTION` line. `Dig deeper` starts `spec-analyst`: read `analyze.md`.
2. If the gate has a `MODE` line: "How do the tasks run?" The options are its three modes, with the cost and the speed of each. Parallel is the default.
3. If the gate has an `OPTIONAL` line: "Which optional tests do you want?" The options are the names on the line. Recommend `none` if the test cases cover each criterion. Else say what a test adds.
4. If the gate has a `MODE` line: "Where does the code run?" Options: `New session (Recommended)`, because the files have all that it needs and the context stays small, and `This session`.

After the answer:

- `Approve`: first run `TOOL mode <name> <mode> --quote "<exact words>"` and `TOOL optional <name> <choice> --quote "<exact words>"`, if the gate asked for them. `approve` refuses a plan whose optional tests have no answer. Then run `TOOL approve <name> --quote "<exact words>"`.
  - `approve` prints `ADR`: do the section "Record the decisions".
  - Then run `TOOL next <name>`, and start the phase that it prints in the same turn. Do not write a summary and stop: the user already said yes.
  - Only if the user selected a new session for the code: give the `CONTINUE` line instead, and stop.
- `Change something`: get the change in the words of the user. Run `TOOL reject <name> --note "<exact words>"`, then `TOOL next <name>`. Make the change.
- A question for other or better options: read `options.md`.
- Another question: answer it with its reason, and nothing that the user did not ask about. Do not change the document. Then ask for the approval again.

"Sounds good" and "whatever you think" are not an explicit yes: ask one more time.

## Record the decisions

Each `DECISION` line of `approve` is a candidate for an architecture decision record (ADR).

1. Select the significant ones: a real alternative existed, and a later change of the choice is expensive. Examples are the design approach, a dependency, a data model, a public interface, the owner of a state, or the owner of the commit.
2. Ask one question: "Do you want to record these decisions in `docs/adr/`?" List each candidate in one line: record or skip, and the reason.
   - A design approach that the user selected is the first item, and you recommend to record it. The next spec then follows the same structure.
   - An `OFFER design-approach` line: this repository has code. If no decision record holds its design approach, offer that record in the same question, with the name that the design gives. Then run `TOOL offer <name> --yes design-approach - `, or `--no design-approach`, with the question and the exact answer. A no holds for each later spec.
   - If no candidate is significant, recommend no.
   If the user already answered, do not ask.
3. On a yes, read the file on the `ADR` line and do its steps for the decisions that the user selected.
4. Then give a link to each new file, for example `[0004-keep-sessions.md](docs/adr/0004-keep-sessions.md)`, and go on in the same turn. The user reads the files later. `/spec-adr <name>` records the decisions later.

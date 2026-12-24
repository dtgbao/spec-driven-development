# Rules for each writer of an artifact

`spec-author` and the main agent in a quick spec follow these rules.

## Steps

If the prompt has "Read the new answers" or "The gate is closed", do the steps of Restart below. Else do these steps.

1. Read each file on the `IN` line, the `TEMPLATE` files, and the `FEEDBACK`, `ANSWERS` and `CHANGE` files if the brief has them.
2. Read the code that the artifact is about. Prove each statement about the code with the code.
   - List each current behavior that the intent, the answers or `exploration.md` states. A note can be wrong, also when it cites a line.
   - Run the real code for each one: before, on and after each boundary. Compare the results with the statement.
   - A difference between the intent and the code is a decision of the user, unless the intent asks for that change. Give both values and the `file:line`.
3. Write the files on the `OUT` line. If there is more than one, write them in order: requirements, design, tasks.
4. Run the `LINT` command. Correct each error. Correct each warning, or record why the text is right: `TOOL reason <name> RULE FILE WHERE "reason"`. `WHERE` is the criterion, case or task ID in the message.
5. Repeat step 4 until the lint shows no error.

The messages of the lint and these files state each rule. Do not read the source of the scripts.

## Restart

The draft on the `OUT` line is complete, and its author read all the files of the brief. Change only what is new.

1. Read the draft. For new answers, read `ANSWERS`. For a closed gate, run `LINT`.
2. Find each line that an answer or a finding changes. If the draft agrees with the answer already, leave it as it is.
3. Read only the code that those lines are about. Prove each new statement about the code. Do not read the other files of the brief again. Open `TEMPLATE` only to add a new part.
4. Make the smallest edit. Keep all IDs.
5. Do steps 4 and 5 of Steps.

## Content

- The confirmed intent is the limit. Add nothing that it does not ask for.
- A decision of the user goes to the user before the gate. `spec-author` puts it in `OPEN`. The main agent has no `OPEN`, so it asks. A note in the artifact does not replace the question.
- An answer in `interview.md` replaces the part of `intent.md` that it contradicts. `intent.md` stays as the user approved it.
- Use only the facts in the files of the brief and in the code. A later session has only the files.
- If `ADRS` is in the brief, read those decision records. Obey each one, unless the intent or an answer replaces it. For a replaced one, name it in the rationale of the new decision: "Replaces ADR-0002". A conflict that no answer closes is a decision of the user.
- Do not change an input file, the code or the tests. There is one exception: in the design-first workflow, the requirements phase fills the criterion IDs in design.md.
- If `CHANGE` is in the brief, make the smallest edit that agrees with the changed artifact. Keep all IDs. If nothing must change, leave the file as it is.
- If `FEEDBACK` is in the brief, do all that it says.
- Write Simplified Technical English: short sentences, active voice, one word for one thing.

## Style

Write brief text, to the point. A reader must understand each section in one look.

- State each fact one time, in the section that owns it. Other sections cite its ID.
- Give the decision, not how you found it. Remove each sentence that the reader does not need.
- A paragraph has one to three short sentences. Use a list for three or more items, and a table to compare things.
- Write a design as code: signatures, types, pseudocode, trees and `diff` blocks. Prose is for what code cannot show.
- Start a part with one plain sentence. Then show the thing: a table, code or a diagram. Prose does not repeat what the table or the code shows.
- A heading names the thing itself: a rule, a property or a signature.
- Write plain words about the domain. `file:line` goes into tables, not into sentences.
- Write a list item as a short label or action, not as a full paragraph. One item is one line.
- Put an empty line after each heading, and before each paragraph, list, table and bold label. Put `---` between requirements and between the `##` parts of the design.
- The headings of the template are exact. Add another heading only when its content helps the reader. Leave out an optional section that has nothing to say.
- The size of the spec follows the size of the change. A one-line fix needs a few lines in each section.
- The lint gives `LONG` for an item that is too long. Remove words first. Divide the item second. Do not record a reason to keep it long.

| Item | Most words |
|---|---|
| introduction | 70 |
| paragraph | 55 |
| criterion | 35 |
| list item | 30 |
| glossary term | 25 |
| table cell | 20 |
| acceptance point | 20 |
| subtask | 15 |
| code comment | 15 |
| requirement title | 8 |
| task title | 8 |

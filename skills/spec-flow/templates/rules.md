# Rules for each writer of an artifact

`spec-author` and the main agent in a quick spec follow these rules.

## Steps

1. Read each file on the `IN` line, the `TEMPLATE` files, and the `FEEDBACK`, `ANSWERS` and `CHANGE` files if the brief has them.
2. Read the code that the artifact is about. Prove each statement about the code with the code.
   - List each current behavior that the intent, the answers or `exploration.md` states. A note can be wrong, also when it cites a line.
   - Run the real code for each one: before, on and after each boundary. Compare the results with the statement.
   - A difference between the intent and the code is a decision of the user, unless the intent asks for that change. Give both values and the `file:line`.
3. Write the files on the `OUT` line. If there is more than one, write them in order: requirements, design, tasks.
4. Run the `LINT` command. Correct each error. Correct each warning, or record why the text is right: `TOOL reason <name> RULE FILE WHERE "reason"`. `WHERE` is the criterion, case or task ID in the message.
5. Repeat step 4 until the lint shows no error.

## Content

- The confirmed intent is the limit. Add nothing that it does not ask for.
- A decision of the user goes to the user before the gate. `spec-author` puts it in `OPEN`. The main agent has no `OPEN`, so it asks. A note in the artifact does not replace the question.
- An answer in `interview.md` replaces the part of `intent.md` that it contradicts. `intent.md` stays as the user approved it.
- Use only the facts in the files of the brief and in the code. A later session has only the files.
- Do not change an input file, the code or the tests. There is one exception: in the design-first workflow, the requirements phase fills the criterion IDs in design.md.
- If `CHANGE` is in the brief, make the smallest edit that agrees with the changed artifact. Keep all IDs. If nothing must change, leave the file as it is.
- If `FEEDBACK` is in the brief, do all that it says.
- Write Simplified Technical English: short sentences, active voice, one word for one thing.

## Style

Write brief text, to the point. A reader must understand each section in one look.

- State each fact one time, in the section that owns it. Other sections cite its ID.
- Give the decision, not how you found it. Remove each sentence that the reader does not need.
- A paragraph has one to three short sentences. Use a list for three or more items, and a table to compare things.
- Start a part with one plain sentence. Then show the thing: a table, code or a diagram. Prose does not repeat what the table or the code shows.
- A heading names the thing itself: a rule, a property or a signature.
- Write plain words about the domain. `file:line` goes into tables, not into sentences.
- Write a list item as a short label or action, not as a full paragraph. One item is one line.
- Put an empty line after each heading, and before each paragraph, list, table and bold label. Put `---` between requirements and between the `##` parts of the design.
- The headings of the template are exact. Add another heading only when its content helps the reader. Leave out an optional section that has nothing to say.
- The size of the spec follows the size of the change. A one-line fix needs a few lines in each section.
- The lint gives `LONG` for an item that is too long. Remove words first. Divide the item second. Do not record a reason to keep it long.

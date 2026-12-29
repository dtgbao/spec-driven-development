# Rules for the writer of a document

The main agent writes each document and follows these rules.

## Steps

If each file on the `OUT` line exists, do the steps of Change a draft. Else do these steps.

1. Read each file on the `IN` line, the `TEMPLATE` files, and the `FEEDBACK`, `ANSWERS` and `CHANGE` files if the brief has them.
2. Read the code that the artifact is about. Prove each statement about the code with the code.
   - List each current behavior that the agreed understanding, the answers or a file of the explorers states. A note can be wrong, also when it cites a line.
   - Run the real code for each one: before, on and after each boundary. Compare the results with the statement.
   - A difference between the understanding and the code is a decision of the user, unless the user asked for that change. Give both values.
3. Write the files on the `OUT` line. If there is more than one, write them in the order of the line. Run step 4 after each file.
4. Run the `LINT` command. Correct each error. Repeat until it shows none.
5. Read the document one time against `Style` below and the `Rules` of its template. Correct what does not agree. The lint cannot find this.

The lint checks only the form and the links that the next step reads. Its messages and these files state each rule. Do not read the source of the scripts.

## Change a draft

1. For new answers, read `ANSWERS`. For a rejected gate, read `FEEDBACK`. For a sync, read `CHANGE`. For a closed gate, run `LINT`.
2. Find each line that an answer or a finding changes. If the draft agrees already, leave it as it is.
3. Prove each new statement about the code. Open `TEMPLATE` only to add a new part.
4. Make the smallest edit. Keep all IDs.
5. Do step 4 of Steps. Do step 5 for the lines that you changed.

## Content

- The agreed understanding is the limit. It is the last part `Understanding` of `interview.md`. Add nothing that it does not ask for.
- Ask the user about each decision that is theirs, before the gate. A note in the document does not replace the question.
- A later answer in `interview.md` replaces the part of the understanding that it contradicts.
- Use only the facts in the files of the brief and in the code. A later session has only the files.
- If the brief has a `STANDARDS` line, read that file. It has one line for each rule, below the globs of its files. The design and the tasks obey the rules that match the change. Open `rules/<ID>.md` for an example. Cite the rule ID where a decision follows a rule.
- If the brief has a `PROPOSALS` line, read that file. It has what the coding standards leave to a tool or a test. The design names the lint settings in Project Files, and gives a test case to each item of `## Tests` that the change touches. The first task gets the lint settings from the script.
- If the brief has an `OPTIONS` line, read that file. The official docs decide what is correct. Repositories and blogs show only what people use. The design obeys the practices of each option that the user selected. The other options are only a record.
- If `SYSTEM` is in the brief, read that system design. Obey each decision, each contract and each number that this spec touches. Name the file in the rationale. Build only the row of its Specs that this spec has.
- If `ADRS` is in the brief, read those decision records. Obey each one, unless an answer replaces it. For a replaced one, name it in the rationale of the new decision: "Replaces ADR-0002". A conflict that no answer closes is a decision of the user.
- Do not change an input file, the code or the tests. There is one exception: in the design-first workflow, the requirements phase fills the criterion IDs in design.md.
- If `CHANGE` is in the brief, make the smallest edit that agrees with the changed document. Keep all IDs. If nothing must change, leave the file as it is.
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
- Leave no `<placeholder>` and no "TODO". An open decision is a question for the user.
- The table has the usual limits. For an item that is too long, remove words first. Divide the item second.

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

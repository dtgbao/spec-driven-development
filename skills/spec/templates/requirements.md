# How to write requirements.md

Headings are exact, because the lint reads them.

```markdown
# Requirements Document

## Introduction

<Two or three sentences: who has the problem, what goes wrong today, and what changes.>

### Success Criteria

- **Flow:** <Who does what, and what they see at the end>
- **Typical input:** <The kind and the size that people really use, with an example file if the user gave one>
- **Result:** <A result to measure, such as "the other pages answer in less than 300 ms">

## Out of Scope

- <What the user decided not to build. Write "Nothing" if there is no such item.>

## Glossary

| Term | Definition |
|------|-----------|
| **<Term>** | <One meaning. Use the word that the people of the domain use.> |

## Requirements

### Requirement 1: <Verb and Object, such as "Renew an Active Loan">

**User Story:** As a <person>, I want <action>, so that <benefit>.

#### Acceptance Criteria

1. WHEN <trigger>, THE <component> SHALL <one observable result>
2. IF <wrong input or failure>, THEN THE <component> SHALL <one observable result>

---

### Requirement 2: <Next Rule, such as "Reject Renewal of an Overdue Loan">
```

## Design-first workflow

design.md holds the agreed understanding. The Introduction here is then one sentence that points to it.

1. Write the criteria from the understanding, the answers and the design. A criterion says what a person sees, not how the design does it.
2. In design.md, fill the criterion IDs:
   - Replace each `pending` at the end of a test case and a V case.
   - Add the `**Validates: Requirements X.Y**` lines.
   - At level low, add the criterion as a suffix to each comment whose reason or error is in a criterion: `# so no day is lost (1.1)`.
   - Add a test case at a present seam for each criterion that has none. This needs no question, because the gate shows both files. A new seam is a decision of the user.
3. Check design.md against the criteria and against itself:

| Look at | A defect |
|---|---|
| Each criterion | No part of the design gives its result, or a part gives a different result |
| Each route, call and message that a part uses | No part defines it, or its data does not have what the receiver needs |
| Each message and job | No component handles it, or nothing says what occurs after the last attempt |
| Each retry | Its input can be gone before the retry, for example a deleted temporary file |
| Each stored item: row, file, link | Nothing deletes it, and no sentence says that it stays |
| Each pair of rules | One input gives two results, or one rule shows what another rule hides |
| Each limit and time | Two parts give different values, or the design cannot satisfy the limit |

4. Ask the user about each defect: an input that shows it, your recommended change and the other option. A design with no defect is a good result. Do not report style.
5. Change nothing else in design.md, because the user approved it. After the answers, change only the parts that the answer names.

## Rules

- One requirement is one rule with one to four criteria. A refusal is its own requirement: an unknown item and a closed item are two refusals. The title has eight words or less.
- The Introduction gives the last `Understanding` of `interview.md` in your own short words. Do not copy the fields, and do not repeat a rule that a criterion states.
- `Success Criteria` is the quality bar of the change. The review stops the change only for a defect in this list, a loss of data, a security hole or a broken build.
  - Write one `Flow` for each main flow, and one `Typical input` for each kind of input. Most changes need one to four of each. Add a `Result` only if the user gave one.
  - Take the items from the user. A rare form of an input does not go here. Its criterion still applies, but its defect does not stop the change.
- `Out of Scope` tells the reviewer what is later work. Take each item from the user.
- If constraints matter to the reader, put them below the Introduction in a short list with its own `###` heading. Most small features need none.
- The person of a user story is a real person who gets the benefit, not "a system".
- EARS forms: `WHEN` (event), `WHILE` (state), `IF … THEN` (failure), `WHERE` (option), `THE` (always). Each criterion has one `SHALL`.
- One criterion is one behavior that one test can prove. Write exact values: dates, limits, messages.
- **Nothing technical.** Write what a person sees, not how the code does it. Name no class, function, library, table, route, setting or source file. The design has them.
  - Not "raise a `LoanError` with `renewal limit reached`", but "refuse the renewal with the message `renewal limit reached`". Not "keep `due` unchanged", but "keep the due date unchanged".
  - A technical wish of the user is not a requirement. `spec.py park` keeps it for the design.
  - Only if the people who use the product are developers, a name that they type is a result: a command, a public function or a route.
- A goal for later, such as "easy to add a format", is a constraint. Put it below the Introduction. Do not write "no code needs an edit" as a criterion, because no test can prove it.
- For each `WHEN`, look for its failure, its boundary and its repeat. Add a criterion, or an `Out of Scope` item.
- A boundary, such as a date or a limit, has three sides: before, on and after. Write a criterion for each side.
- Look for each existing rule that stays and that the change can touch, such as a limit. Write one criterion that shows the new behavior at that limit, for example "WHEN a cart has the maximum of 20 items, THE Shop SHALL change the quantity of an item".
- A refusal also states what stays unchanged, in its own `IF` criterion, for example "SHALL keep the due date unchanged". For an unknown item, it is all the data: "SHALL keep all loans unchanged".
- If an answer says that a failure does not go to another system, that is a result. Write it in an `IF` criterion, not only as a constraint: "IF the mail server refuses the mail 3 times, THEN THE Mailer SHALL send no mail through the second server".
- If two refusals can apply at the same time, say which one comes first, in a criterion of that refusal. Example: "IF the cart is empty and the coupon is expired, THEN THE Shop SHALL give the error `cart is empty`".
- Start from the facts in `.flow/exploration/` for the current behavior, and prove each one that a criterion uses. Do not state a guess as a fact. It is a decision of the user.
- If the understanding gives a value of a behavior that exists today, such as a fee, check the value in the code. If the code differs, and the user did not ask to change that behavior, it is a decision of the user. Do not write the value as a criterion before the answer.
- Things that you will not build go to `Out of Scope`, not into a criterion.
- Write the criteria of each requirement as a numbered list that starts at 1. Other files cite item 1 of Requirement 2 as `2.1`.
- Put an empty line and `---` between two requirements. Put none after the last one.

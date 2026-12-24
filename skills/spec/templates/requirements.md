# How to write requirements.md

Headings are exact, because the lint reads them.

```markdown
# Requirements Document

## Introduction

<Two or three sentences: who has the problem, what goes wrong today, and what changes.>

## Glossary

| Term | Definition |
|------|-----------|
| **<Term>** | <One meaning. Use the name that the code uses.> |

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

design.md holds the intent. The Introduction here is then one sentence that points to it.

1. Write the criteria from the intent, the answers and the design.
2. In design.md, replace `pending` in the criteria cells, and add the `**Validates: Requirements X.Y**` lines. Add a test case at a present seam for each criterion that has none. This needs no question, because the gate shows both files. A new seam is a decision for `OPEN`.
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

4. Put each defect in `OPEN`: the heading in design.md, an input that shows the defect, your recommended change and the other option. A design with no defect is a good result. Do not report style.
5. Change nothing else in design.md, because the user approved it. After the user answers, change only the parts that the answer names.

## Rules

- One requirement is one rule with one to four criteria. A refusal is its own requirement: an unknown item and a closed item are two refusals. The title has eight words or less.
- The Introduction gives the confirmed intent of intent.md in your own short words. Do not copy the fields, and do not repeat a rule that a criterion states.
- If constraints or excluded things matter to the reader, put them below the Introduction in a short list with its own `###` heading. Select the headings that this feature needs. Most small features need none.
- EARS forms: `WHEN` (event), `WHILE` (state), `IF … THEN` (failure), `WHERE` (option), `THE` (always). Each criterion has one `SHALL`.
- One criterion is one behavior that one test can prove. Write exact values: dates, limits, messages.
- Write what the user or the caller can observe, not how the code does it. A criterion names no design pattern, and no class, module or file that the change adds. For a new error, give its present base class, its code and its message.
- A goal for the code, such as "easy to extend", is a constraint. Put it below the Introduction. Its criterion gives a result that a test can see: "WHEN the app has an export format that is not built in, THE Export SHALL write the file in that format". Do not write "no code needs an edit" as a criterion, because no test can prove it.
- For each `WHEN`, look for its failure, its boundary and its repeat. Add a criterion, or an `Out of scope` item.
- A boundary, such as a date or a limit, has three sides: before, on and after. Write a criterion for each side.
- Look for each existing rule that stays and that the change can touch, such as a limit. Write one criterion that shows the new behavior at that limit, for example "WHEN a cart has the maximum of 20 items, THE Shop SHALL change the quantity of an item".
- A refusal also states what stays unchanged, in its own `IF` criterion, for example "SHALL keep `due` unchanged". For an unknown item, it is all the data: "SHALL keep all loans unchanged".
- If the intent or an answer says that a failure does not go to another system, that is a result. Write it in an `IF` criterion, not only as a constraint: "IF the mail server refuses the mail 3 times, THEN THE Mailer SHALL send no mail through the second server".
- If two refusals can apply at the same time, say which one comes first, in a criterion of that refusal. Example: "IF the cart is empty and the coupon is expired, THEN THE Shop SHALL give the error `cart is empty`".
- Start from the facts in exploration.md for the current behavior, and prove each one that a criterion uses. Do not state a guess as a fact. It is a decision of the user.
- If the intent gives a value of a behavior that exists today, such as a fee, check the value in the code. If the code differs, and the intent does not ask to change that behavior, it is a decision of the user. Do not write the value of the intent as a criterion before the answer.
- Things that you will not build go to `Out of scope`, not into a criterion.
- Write the criteria of each requirement as a numbered list that starts at 1. Other files cite item 1 of Requirement 2 as `2.1`.
- Put an empty line and `---` between two requirements. Put none after the last one.

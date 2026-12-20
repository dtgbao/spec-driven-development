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

In the design-first workflow, design.md holds the intent. The Introduction here is then one sentence that points to it. Also replace `pending` in the criteria cells of design.md, and add the `**Validates: Requirements X.Y**` lines. Change nothing else in design.md.

## Rules

- One requirement is one rule with one to four criteria. A refusal is its own requirement. The title has eight words or less.
- The Introduction gives the confirmed intent of intent.md in your own short words. Do not copy the fields, and do not repeat a rule that a criterion states.
- If constraints or excluded things matter to the reader, put them below the Introduction in a short list with its own `###` heading. Select the headings that this feature needs. Most small features need none.
- EARS forms: `WHEN` (event), `WHILE` (state), `IF … THEN` (failure), `WHERE` (option), `THE` (always). Each criterion has one `SHALL`.
- One criterion is one behavior that one test can prove. Write exact values: dates, limits, messages.
- Write what the user can observe, not how the code does it.
- For each `WHEN`, look for its failure, its boundary and its repeat. Add a criterion, or an `Out of scope` item.
- A boundary, such as a date or a limit, has three sides: before, on and after. Write a criterion for each side.
- A refusal also states what stays unchanged, for example "SHALL keep `due` unchanged".
- Use the facts in exploration.md for the current behavior. Do not state a guess as a fact. Put it in `OPEN`.
- If the intent gives a value of a behavior that exists today, such as a fee, check the value in the code. If the code differs, and the intent does not ask to change that behavior, put it in `OPEN`.
- Things that you will not build go to `Out of scope`, not into a criterion.
- Write the criteria of each requirement as a numbered list that starts at 1. Other files cite item 1 of Requirement 2 as `2.1`.
- Put an empty line and `---` between two requirements. Put none after the last one.

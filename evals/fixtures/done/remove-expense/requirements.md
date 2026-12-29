# Requirements Document

## Introduction

Staff sometimes add a wrong expense to a report. Today they must make a new report and type each expense again. `Report.remove` takes one expense out of a report that is not submitted, so staff can correct the report.

### Success Criteria

- **Flow:** Staff remove a wrong expense from an open report, and the total is correct
- **Typical input:** A report with 1 to 20 expenses

### Constraints

- The stored receipt file of a removed expense stays, because finance keeps each file for the audit. `Report` holds only the receipt key and does not touch files.
- Standard library only.

## Out of Scope

- Deleting stored receipt files.
- Removing from a submitted report, and un-submitting a report.
- Editing an expense.
- Removing many expenses in one call.

## Glossary

| Term | Definition |
|------|-----------|
| **Report** | A group of expenses of one employee, in `expenses` by expense id. |
| **Expense** | One cost line with an id, a title, an amount and an optional receipt key. |
| **Submitted report** | A report with `submitted` set to true. No code sets it back to false. |

## Requirements

### Requirement 1: Remove an Expense from an Open Report

**User Story:** As a staff member, I want to remove a wrong expense from my report, so that I do not make a new report.

#### Acceptance Criteria

1. WHEN `remove` gets the id of an expense of a report that is not submitted, THE Report SHALL delete that expense from `expenses` and keep the other expenses
2. WHEN `remove` gets the id of an expense of a report that is not submitted, THE Report SHALL leave that expense out of `total()`
3. WHEN `remove` gets the id of an expense of a report that is not submitted, THE Report SHALL return `None`
4. WHEN `remove` gets the id of the only expense of a report, THE Report SHALL have no expense and give `total()` of `Decimal("0.00")`

---

### Requirement 2: Refuse Removal from a Submitted Report

**User Story:** As finance, I want a submitted report to stay as it is, so that the report that we audit does not change.

#### Acceptance Criteria

1. IF the report is submitted, THEN THE Report SHALL raise `ReportError` with the message `report is submitted: <id>`, where `<id>` is the id of the report
2. IF the report is submitted, THEN THE Report SHALL keep `expenses` and `total()` unchanged

---

### Requirement 3: Check Submitted State First

**User Story:** As a staff member, I want one clear error for a submitted report, so that I know why I cannot remove.

#### Acceptance Criteria

1. WHEN the report is submitted and the expense id is unknown, THE Report SHALL raise `report is submitted: <id>` and not `unknown expense: <id>`

---

### Requirement 4: Refuse Removal of an Unknown Expense

**User Story:** As a staff member, I want an error for an id that the report does not have, so that I see my mistake.

#### Acceptance Criteria

1. IF the report is not submitted and has no expense with the given id, THEN THE Report SHALL raise `ReportError` with the message `unknown expense: <id>`, where `<id>` is the expense id
2. IF the report is not submitted and has no expense with the given id, THEN THE Report SHALL keep `expenses` unchanged
3. WHEN `remove` gets the id of an expense that an earlier `remove` took out, THE Report SHALL raise `unknown expense: <id>`

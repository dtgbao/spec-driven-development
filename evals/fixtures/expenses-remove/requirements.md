# Requirements Document

## Introduction

Staff sometimes add a wrong expense to a report. Today they must make a new report and type each expense again. This change lets them take one expense out of a report before they submit it.

### Out of scope

- An undo, and a change of an expense.
- A removal of many expenses in one call.
- A deletion of the stored receipt file. Finance keeps each file for the audit.

## Glossary

| Term | Definition |
|------|-----------|
| **Expense** | One line of a report, with an id, a title and an amount. |
| **Removal** | One call that takes one expense out of a report. |
| **Submitted report** | A report that finance can pay. |

## Requirements

### Requirement 1: Remove an Expense

**User Story:** As an employee, I want to remove a wrong expense, so that I do not type the report again.

#### Acceptance Criteria

1. WHEN an employee removes an expense, THE Report SHALL keep only the other expenses
2. WHEN an employee removes an expense, THE Report SHALL give a total without its amount
3. WHEN an employee removes an expense that has a receipt, THE Report SHALL keep only the other expenses

---

### Requirement 2: Use the Report After a Removal

**User Story:** As an employee, I want to continue with the same report, so that I can correct my error.

#### Acceptance Criteria

1. WHEN an employee adds an expense with the id of a removed expense, THE Report SHALL accept it
2. WHEN an employee removes the only expense that has no receipt, THE Report SHALL accept the next submission

---

### Requirement 3: Refuse an Unknown Expense

**User Story:** As an employee, I want an error for a wrong id, so that I see that nothing was removed.

#### Acceptance Criteria

1. IF the report does not have the expense `e9`, THEN THE Report SHALL refuse its removal with a `ReportError` and the message `unknown expense: e9`
2. IF the Report refuses an unknown expense, THEN THE Report SHALL keep all expenses unchanged

---

### Requirement 4: Refuse a Change of a Submitted Report

**User Story:** As finance, I want a submitted report to stay the same, so that I pay the correct amount.

#### Acceptance Criteria

1. IF the report `r1` is submitted, THEN THE Report SHALL refuse a removal with a `ReportError` and the message `report is submitted: r1`
2. IF the Report refuses a removal from a submitted report, THEN THE Report SHALL keep all expenses unchanged
3. IF the report `r1` is submitted and does not have the expense, THEN THE Report SHALL give the message `report is submitted: r1`

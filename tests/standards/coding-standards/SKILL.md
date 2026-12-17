---
name: coding-standards
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standards

## When to Apply

Use these rules when you:
- Add or change a module in `src/lending/`
- Change a loan rule, an amount of money or a date
- Add or change a test
- Review or plan a change of the lending package

## How to Use

Read the reference of each topic that your task touches, for example:

```
references/code-conventions.md
references/testing-standards.md
```

Each reference contains:
- An `Applies to` line with the files and the tasks of the topic
- An index table with the ID, the impact and the text of each rule
- One section for each rule: what goes wrong, an incorrect example and a correct example
- A `## Reference` list of the official docs pages, if a rule uses one

## Topics

| Priority | Topic | Impact | Prefix | Reference |
|---|---|---|---|---|
| 1 | Code conventions | CRITICAL | `code-` | [code-conventions](references/code-conventions.md) |
| 2 | Testing standards | HIGH | `test-` | [testing-standards](references/testing-standards.md) |

## Quick Reference

### Code conventions (CRITICAL)

Applies to: `src/**/*.py`, or when you add a module or a function

- `code-decimal-money` - Keep each amount of money in a Decimal
- `code-date-argument` - Get the date from the caller
- `code-loan-error` - Raise LoanError for each broken loan rule

### Testing standards (HIGH)

Applies to: `tests/**/*.py`, or when you add or change a test

- `test-fixed-day` - Use one constant date in each test
- `test-public-entry` - Test through the package entry

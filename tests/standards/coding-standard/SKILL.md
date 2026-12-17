---
name: coding-standard
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standard

This skill holds the rules that the code does not show. The repository has no formatter config and no linter config.

## Product

The lending package holds the loan rules of one library branch. Staff tools call it.
A member can have 3 loans at a time.
The branch servers have no package index, so the code uses the standard library only.

## Tech Stack

| Area | Use | Docs |
|---|---|---|
| Language | Python 3.11, standard library only | https://docs.python.org/3.11/library/ |
| Tests | `unittest` | https://docs.python.org/3.11/library/unittest.html |

For a framework API that no rule covers, read the Docs page of its version first. Name the URL in your report.

## Structure

```
lending/
├── src/
│   └── lending/   catalog.py has the books, loans.py has the rules, report.py reads the loans
└── tests/         one test file for each module
```

## Topics

| Priority | Topic | Impact | Prefix | Reference |
|---|---|---|---|---|
| 1 | Code conventions | CRITICAL | `code-` | [code-conventions](references/code-conventions.md) |
| 2 | Testing standards | HIGH | `test-` | [testing-standards](references/testing-standards.md) |

Read the reference before you write code.
Cite the rule ID when you apply a rule or find a break.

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

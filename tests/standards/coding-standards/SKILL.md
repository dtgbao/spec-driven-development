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

1. Find each topic below that has your files or your task on an area line.
2. Obey each rule of that area. A rule line is the full rule.
3. Open `rules/<ID>.md` for the reason, an incorrect example and a correct example.

## Rules

### Code conventions

All areas: `src/**/*.py`

- `code-conventions/loan-changes-in-library` (HIGH) - Change a loan only in a method of Library
- `code-conventions/report-stores-no-figure` (MEDIUM) - Calculate each figure of a report from the loans

### Data access

Backend: `src/lending/loans.py`, `src/lending/catalog.py`

- `data-access/be-find-by-key` (MEDIUM) - Get a loan or a book by its key from the dictionary

### Testing standards

All areas: `tests/**/*.py`

- `testing-standards/one-rule-in-each-test` (MEDIUM) - Test one loan rule in each test

### Git workflow

All areas: when you write a commit

- `git-workflow/reason-in-the-commit` (LOW) - Give the reason for a changed loan rule in the commit message

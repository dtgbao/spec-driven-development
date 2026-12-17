---
name: coding-standard
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standard

This skill holds the rules that the code does not show.

## Product

The price service of the shop desk.
Staff look up the price of an item by its code.

## Tech Stack

| Area | Use | Docs |
|---|---|---|
| API | FastAPI 0.115 | https://fastapi.tiangolo.com/advanced/lifespan/ |
| Models | Pydantic 2.11 | https://pydantic.dev/docs/validation/2.11/get-started/migration/ |

For a framework API that no rule covers, read the Docs page of its version first. Name the URL in your report.

## Structure

```
price-service/
├── app/     main.py has the routes, store.py loads the prices
└── tests/   one test file for the routes
```

## Topics

| Priority | Topic | Impact | Prefix | Reference |
|---|---|---|---|---|
| 1 | API standards | CRITICAL | `api-` | [api-standards](references/api-standards.md) |

Read the reference before you write code.
Cite the rule ID when you apply a rule or find a break.

## Quick Reference

### API standards (CRITICAL)

Applies to: `app/**/*.py`, or when you add a route

- `api-cents` - Keep each price in integer cents
- `api-lifespan` - Load the data in a lifespan handler

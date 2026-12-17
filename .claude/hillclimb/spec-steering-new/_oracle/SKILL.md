---
name: coding-standards
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standards

## When to Apply

Use these rules when you:
- Add or change a route in `app/main.py`
- Change how the service loads or stores a price
- Review or plan a change of the price service

## How to Use

Read the reference of each topic that your task touches, for example:

```
references/api-standards.md
```

Each reference contains:
- An `Applies to` line with the files and the tasks of the topic
- An index table with the ID, the impact and the text of each rule
- One section for each rule: what goes wrong, an incorrect example and a correct example
- A `## Reference` list of the official docs pages, if a rule uses one

## Topics

| Priority | Topic | Impact | Prefix | Reference |
|---|---|---|---|---|
| 1 | API standards | CRITICAL | `api-` | [api-standards](references/api-standards.md) |

## Quick Reference

### API standards (CRITICAL)

Applies to: `app/**/*.py`, or when you add a route

- `api-cents` - Keep each price in integer cents
- `api-lifespan` - Load the data in a lifespan handler

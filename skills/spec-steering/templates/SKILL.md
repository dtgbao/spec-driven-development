---
name: coding-standards
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standards

## When to Apply

Use these rules when you:
- <a task of this repository that the rules cover, for example "Add or change an API endpoint">
- <...>
- Review or plan a change of this repository

<`steering.py index <folder> --write` writes the three sections below from the references. Do not write them by hand. Their form:>

## How to Use

Read the reference of each topic that your task touches, for example:

```
<the first 3 references of the Topics table, or fewer>
```

Each reference contains:
- An `Applies to` line with the files and the tasks of the topic
- An index table with the ID, the impact and the text of each rule
- One section for each rule: what goes wrong, an incorrect example and a correct example
- A `## Reference` list of the official docs pages, if a rule uses one

## Topics

| Priority | Topic | Impact | Prefix | Reference |
|---|---|---|---|---|
| 1 | <Topic> | <the highest impact of its rules> | `<prefix>-` | [<topic>](references/<topic>.md) |
| 2 | <Topic with areas> | <...> | `<be>-<prefix>-`, `<fe>-<prefix>-` | [backend](references/backend/<topic>.md), [frontend](references/frontend/<topic>.md) |

## Quick Reference

### <Topic> (<IMPACT>)

Applies to: <the `Applies to` line of the reference>

- `<prefix>-<words>` - <the rule>

### <Topic with areas> (<IMPACT>)

#### Backend (<IMPACT>)

Applies to: <...>

- `<be>-<prefix>-<words>` - <the rule>

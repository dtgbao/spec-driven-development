---
name: coding-standard
description: Coding standards of this repository, with the reason for each rule. Use before you write, change, review or plan code here.
---

# Coding standard

This skill holds the rules that the code and its configs do not show. The configs stay the source of truth for what they hold: <config files, for example `eslint.config.js`, `pyproject.toml`>.

## Product

<What the product does, and for whom. 2 to 4 lines, one idea on each line.>
<Name the one business rule that shapes the code most.>

## Tech Stack

| Area | Use | Docs |
|---|---|---|
| <API, Web, Data, Tests, ...> | <framework and major version, for example Vue 3, Pydantic 2 or Python >=3.14> | <the official docs URL of that version> |

Versions come from <the lock files>.

For a framework API that no rule covers, read the Docs page of its version first. Name the URL in your report.

## Structure

```
<repository>/
├── <folder>/          <what it holds, and what it must not hold>
│   ├── <folder>/      <...>
│   └── <folder>/      <...>
└── <folder>/          <...>
```

<`steering.py index <folder> --write` writes the two sections below from the references. Do not write them by hand. Their form:>

## Topics

| Priority | Topic | Impact | Prefix | Reference |
|---|---|---|---|---|
| 1 | <Topic> | <the highest impact of its rules> | `<prefix>-` | [<topic>](references/<topic>.md) |
| 2 | <Topic with areas> | <...> | `<be>-<prefix>-`, `<fe>-<prefix>-` | [backend](references/backend/<topic>.md), [frontend](references/frontend/<topic>.md) |

Read the reference before you write code.
Cite the rule ID when you apply a rule or find a break.

## Quick Reference

### <Topic> (<IMPACT>)

Applies to: <the `Applies to` line of the reference>

- `<prefix>-<words>` - <the rule>

### <Topic with areas> (<IMPACT>)

#### Backend (<IMPACT>)

Applies to: <...>

- `<be>-<prefix>-<words>` - <the rule>

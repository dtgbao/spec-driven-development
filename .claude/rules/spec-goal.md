---
paths:
  - "skills/**"
  - "agents/**"
---

# Check each change against the goal

**Goal.** `spec` turns a request into agreed requirements, a design that follows them, and tasks that implement it. Then it proves the result. It works for any project, feature or bugfix, in any language.

**Objectives**

1. `spec` works alone, with only its own subagents. Each other skill can be absent. One exception: the security scan needs `security`, because the checklists are its rules.
2. If a companion skill is installed (`spec-setup`, `spec-steering`, `spec-system`, `spec-adr`), `spec` asks the user about it.
3. If a `verify-<app>` skill exists, the app verification is required.
4. The advisor skills (`tech-stack`, `design-approaches`, `design-patterns`, `database-design`, `security`, `devsecops`) are examples of a method. `spec` researches what they do not have.
5. The security scan is not a spec. It starts only on an explicit request, changes no code and ends at its report.
6. The scripts help the agent to write the correct form. They do not judge the content.

## Before you edit

Answer each question. The words Gate, Check and Guidance are in `GLOSSARY.md`.

| Question | If no |
|---|---|
| Does the change also work for a Go, a Rust and a Swift project? | Let the agent find the fact and record it (ADR-0001) |
| Does `spec` still finish when the other skills are absent? | Remove the dependency |
| Does a new check stop only for a wrong form, a broken link or a failed proof? | Write it as guidance in a template |
| Does the change keep each decision for the user, with every option in the chat? | Ask the user |
| Is the change free of support for an old format? | Remove that support. The plugin is not published |
| Does the change come from a problem that occurred, or from a request of the user? | Do not make it |

## A finding of an audit or a review is not an order

Check it against the goal first. A list of languages, a new gate or one more lint rule is usually the wrong fix. Remove the cause.

## When an answer is not clear

Stop before the edit. Show the user the conflict, the options and your recommendation. For a new concept, a new gate or a changed objective, recommend `/grill-with-docs`. Record the result in `GLOSSARY.md`, `DESIGN.md` or `docs/adr/`.

## In your last message

Give one line for each question that had the answer "no", and what you did. If each answer was "yes", write "Goal check: passed".

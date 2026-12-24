# How to write an ADR

The file is `docs/adr/<number>-<title>.md`, for example `docs/adr/0003-use-postgresql.md`. The number has four digits and continues the sequence. Headings are exact, because the lint reads them.

- One file has one decision. A reader needs two minutes: 80 lines or fewer.
- The title is the choice, not the topic: "Use PostgreSQL for the primary database", not "Database".
- Write facts from the sources. Do not invent an advantage, a number or an option. Leave out a `Pros` or `Cons` line that no source supports.
- Write short sentences: 20 words or fewer, one idea in each. No promotion words.
- Do not copy the design or the code. Name them in Sources.

| Section | Content |
|---|---|
| Status | `Proposed`, `Accepted`, `Accepted. Supersedes ADR-0001.`, `Deprecated` or `Superseded by ADR-0002` |
| Date | The day of the decision, `YYYY-MM-DD`. For an approved design, the day of the approval. For the code, the day of the commit that made the choice |
| Context | The problem, the requirements and the limits at that time. Not the solution |
| Decision | What you use and how, in one to three sentences. Then the reason that decided it |
| Alternatives Considered | One `###` part for each real option, with a `- Rejected:` line. If no source names one, write `**No alternative recorded:** <reason>` |
| Consequences | What becomes easier, what becomes harder, and the work that follows. Name at least one cost |
| Sources | The spec, the code, the commit or the person. Put each path in backticks. For code, name the commit too, because the code changes |

````markdown
# ADR-<number>: <The choice, in the imperative>

## Status

Accepted

## Date

<YYYY-MM-DD>

## Context

<The problem in one or two sentences.>

- <A requirement or a limit that decided the choice>

## Decision

<What you use and how.> <The reason that decided it.>

## Alternatives Considered

### <Option>

- Pros: <a fact>
- Cons: <a fact>
- Rejected: <the reason>

## Consequences

- <What becomes easier>
- <What becomes harder, or a cost>

## Sources

- `.specs/<name>/design.md`: Alternatives Considered
- `<path>` at `<commit>`: <what it shows>
````

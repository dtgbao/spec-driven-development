# How to write an ADR

The file is `docs/adr/<number>-<title>.md`, for example `docs/adr/0003-use-postgresql.md`. The number has four digits and continues the sequence. The labels are exact, because the lint reads them.

- One file has one decision. A reader needs one minute: 30 lines or fewer.
- The title is the choice, not the topic: "Use PostgreSQL for the primary database", not "Database".
- Write facts from the sources. Do not invent a reason, a number or an option.
- Write short sentences: 20 words or fewer, one idea in each. No promotion words.
- Do not name a file of `.specs/`, because Git can ignore that folder. Do not name a commit. Write the fact itself.

| Label | Content |
|---|---|
| Status | `Proposed`, `Accepted`, `Deprecated` or `Superseded by ADR-0002`. A record that replaces another one ends the line with ` · Supersedes ADR-0001` |
| Date | The day of the decision, `YYYY-MM-DD`. For an approved design, the day of the approval. For the code, the day of the commit that made the choice |
| Context | The problem and the limits that decided the choice, in 3 sentences or fewer. Not the solution |
| Decision | What you use and how, in 3 sentences or fewer. The last sentence is the reason that decided it |
| Rejected | One line for each real option: its name and why it lost. If no source names one, write `**Rejected:** No alternative recorded: <reason>` |
| Consequences | What becomes easier, what becomes harder, and the work that follows. Name at least one cost. Do not repeat the decision |
| Links | Only pages of the web, for example the docs of the library. With no page, leave the label out |

````markdown
# ADR-<number>: <The choice, in the imperative>

**Status:** Accepted · **Date:** <YYYY-MM-DD>

**Context:** <The problem.> <The limits that decided the choice.>

**Decision:** <What you use and how.> <The reason that decided it.>

**Rejected:**
- **<Option>:** <why it lost>

**Consequences:**
- <What becomes easier>
- <What becomes harder, or a cost>

**Links:**
- <title of the page>: <URL>
````

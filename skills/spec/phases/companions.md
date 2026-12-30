# The offers: companion skills and missing tools

Goal: the user says yes or no to each offer one time. A no holds for the repository, so no later spec asks again.

| You come from | Do |
|---|---|
| `OFFERS` on the output of `next`, or `no answer for` from `agree` or `approach` | Sections 1 and 2 |
| `WAIT` on the output of `next` | Section 3 |

## 1. Prepare

Run `TOOL offer <name>` after the explorers. It prints one line for each offer with no answer. `NO OFFER` means that there is nothing to ask.

| Offer | What it gives | Say in the question |
|---|---|---|
| `standards` | The skill `coding-standards`, from `spec-steering` | Another session writes it. The interview goes on, and only the design waits |
| `verify` | The skill `verify-<app>`, from `spec-setup verify` | Another session writes it. Each spec then ends with a run of the real app |
| `<language> lint`, `format` or `types` | A tool that the repository does not have | The first task of this plan adds the tool, a hook before each commit and a hook for the agent. Old files stay as they are |
| `scans` | Scanners for secrets, for the code and for the packages | The first task adds them to the hook, to the lint command, and to the CI file if there is one |

- For a missing tool, the options are in the rows `Lint`, `Format` and `Types` of the platform tables. The `STACK` line has their index. With no line or no table, run `TOOL research <name> "<language> <kind>"`.
- A tool that exists stays. Never offer to replace it.
- Offer `scans` only if the project has accounts, payments or private data, or if a CI file exists. Else do not ask, and record nothing. It is one question: each scanner, its stage, and what stops a merge. The `DEVSECOPS` line has the table: read `references/scanners.md` next to it. With no line, run `TOOL research <name> scans`. A scanner that the repository has stays.
- Record a yes with `--yes scans`. The `Q:` text names each scanner and its stage, because the design reads it there.

## 2. Ask and record

Ask one question for each offer, in the rounds of the interview. Show the options of a tool as "Show the options" of `SKILL.md` says. Then record the answers:

```
TOOL offer <name> --yes standards --no verify --add "<language> lint=<tool>" --no "<language> types" - <<'ANSWER'
Q: <what you offered, and your recommendation>
A: <exact words of the user>
ANSWER
```

Go on with the interview. `next` gives section 3 when the design must wait.

## 3. Wait for a skill

`WAIT` names a skill that does not exist yet. It comes from another session, because its work would fill this one. Write no design before it.

- **If you have a tool that starts a new session:** start one for each `PROMPT` line, in this same folder, with no worktree. The line is its prompt. Then tell the user which sessions to open, because they ask questions.
- **Else:** give the user each `COMMAND` line for a new session.

In each case, give the `CONTINUE` line for later, and stop. Do not read or change the files of the other session.

When the user or the other session says that the skill is ready, run `TOOL next <name>`. It gives the brief when each skill exists. If the user no longer wants to wait, record it with `TOOL offer <name> --no <offer>` and their exact words.

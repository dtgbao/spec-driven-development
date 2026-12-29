---
name: spec-adr
description: Record significant architecture decisions as ADRs in docs/adr/, from an approved or finished spec in .specs/, from a system design in docs/system/, or from the current code. Use when the user wants an ADR or a decision record, asks to document why the code has its shape, or replaces an earlier decision. The spec skill also offers it after the design is approved.
argument-hint: "[<spec name> | code [<path or topic>]]"
---

# spec-adr

You write one file for each decision. The code shows what exists. An ADR gives the reason, the rejected options and the cost.

- `ADR` is `python3 <folder of this file>/scripts/adr.py`.
- `SPEC` is `python3 <folder of this file>/../spec/scripts/spec.py`.

If the `spec` skill is not installed, leave out each `SPEC` command, and read the documents of `.specs/` yourself. Run both from the repository of the user. Write each command in full. Read `templates/adr.md` before you write.

## 1. Select the source

| User gives | Source |
|---|---|
| `<spec name>`, or a yes in the `spec` skill | The spec. Section 3 |
| A yes in the `spec-system` skill, or a file of `docs/system/` | The system design. Section 3, A system design |
| `code`, a path or a topic | The code. Section 4 |
| Nothing | List the approved specs in `.specs/` whose decisions have no ADR, and the option `code`. Ask which one |

## 2. Find the convention

Run `ADR find`. It prints each ADR folder with the next number and the format, then each ADR with its status.

- `FORMAT template`: use `templates/adr.md`.
- `FORMAT other`: the repository has its own form. Copy its file names, its headings and its markup. Do not run `ADR lint`.
- `CONFLICT`: more than one folder has ADRs. Ask the user which one to use.
- If an ADR already records the decision, do not write a second one. If the decision changed, do section 6.

## 3. Read a spec

1. Run `SPEC decisions <name>`. If it stops, show its message and stop. A decision without an approval is not a record.
2. Each `DECISION` line is a candidate. Read these parts of `design.md`: Design Approach, Key Decisions, Alternatives Considered, Blast Radius, and Migration and Compatibility.
3. Read the Introduction of `requirements.md` or `bugfix.md` for the context.
4. Take the rejected options only from the design. If it names none for a decision, write `No alternative recorded` with the reason. An option that you infer is not a rejected option.
5. For the design approach of a repository with code, the design gives the name. The code gives the folders and the imports, so also do section 4 for it.
6. For a `finished` spec, compare each decision with the code of today. The code is the source of truth. If they differ, tell the user, and use section 4 for that decision.

### A system design

1. Read `docs/system/<name>.md`. If its status is not `Approved`, say so and stop.
2. The candidates are the shape in Overview, each row of Technologies, and Riskiest Mechanism.
3. The document has no rejected options. Take them from this chat. In a new session, ask the user, or write `No alternative recorded` with the reason.

## 4. Read the code

The code is the source of truth for the decision. It does not give the reason.

1. If the user gave no path or topic, look at these places: the design approach (where the rules live, and what each folder can import), the manifests, the storage and its schema, the public interfaces, the module boundaries, the authentication, and the deployment files.
2. Find the decision in the code.
3. Find the reason. Run `git log -S '<symbol>' -- <path>` and read the commit messages. Then read the comments, the docs and the specs in `.specs/`. The commit that made the choice gives the date. The record names no commit.
4. If a document and the code differ, record what the code does. Tell the user about the difference.
5. If no source gives the reason or the rejected options, ask the user. Ask one question in each turn, and give your best guess as a guess.
6. If the user does not know, write that no source gives the reason. Never invent a reason, an option or a number.

## 5. Write the ADRs

1. Keep only the significant decisions. Both conditions are necessary:
   - A real alternative existed.
   - A later change of the choice is expensive.

   Examples are the design approach, a framework or a large dependency, a data model, an authentication method, an API style, hosting, the owner of a state, and the owner of the commit (the service, the adapter or the request). These are not significant:
   - A name, a local function, a check order, or a bug fix of a few lines.
   - A choice that one criterion asks for, or that keeps what the code already does. Two cases are significant: the user refused a real alternative to keep it, or it is the design approach of the app. Without these records, the next spec asks again.
   - A coding rule. It goes into `coding-standards`.
2. Show one line for each candidate: record or skip, and the reason. If none is significant, recommend to record none. Ask which ones to record. If the user already selected them, do not ask again.
3. Write nothing before the yes. Then write one file for each decision, with the next number.
4. The status is `Accepted` for an approved design and for a decision that the code has. Use `Proposed` only if the user says that the decision is open.
5. Run `ADR lint <folder>`. Correct each error in the files that you wrote. For an error in an older ADR, tell the user and do not change it.
6. Give a link to each file, for example `[0004-keep-sessions.md](docs/adr/0004-keep-sessions.md)`, with its decision. Ask the user to read and commit them. Make no commit.
7. If `AGENTS.md` or `CLAUDE.md` exists and does not name the folder, end the report with the line that the user can add: `Architecture decisions: docs/adr/`. Agents then find the records. Do not ask about it, and do not change the file.
8. If the `spec` skill started this, go back to its phase file in the same turn. Do not wait for the user.

If a folder `.specs/*/.flow/` exists, run `SPEC status`. If a spec is in the phase `execute`, tell the user before you write. The check after each wave reports a new file that no task declares. Write the ADR after that run.

## 6. Change a decision

An ADR in `HEAD` is history. Do not delete it, and do not change its reasons.

1. Write a new ADR. Its status line is `**Status:** Accepted · **Date:** <date> · Supersedes ADR-<old number>`.
2. In the old ADR, change only the status: `Superseded by ADR-<new number>`. Its date stays.
3. If a decision ends with no replacement, change its status to `Deprecated`.

An ADR that is not in a commit yet is a draft. Correct it in place.

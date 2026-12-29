# The arena

In an arena, 2 or 3 `spec-architect` subagents design the same system at the same time. Each one writes a full proposal. You merge the best parts, and the user selects. These steps replace the sections "Step 2" and "Step 3" of `SKILL.md`. They start after the yes to Load and Limits.

The working files are in `docs/system/.work/<name>/`. If this folder has the proposals of an earlier session, compare its `brief.md` with the document and the words of the user. If Load and Limits and the request are still the same, continue at section 3. Else delete the old proposals and start at section 1.

## 1. Prepare

1. Find `spec-architect` in your list of agents. If the harness does not have it, tell the user. Ask which way to take: run the `spec-setup` skill and start a new session, or continue with "Step 2" of `SKILL.md` and no arena.
2. Get the number of architects. Use the number of the request, if it is 2 or 3. Else ask: "How many architects design the system?" The options are `2 (Recommended)` and `3`. Say in the question that each one does its own research, so 3 cost more. One architect is no arena, and more than 3 is not possible.
3. Write `docs/system/.work/.gitignore` with the one line `*`.
4. Write `criteria.md` in the working folder before a proposal exists: 3 to 6 criteria that decide which proposal is best. Each one is a number, a limit or a function of Load and Limits. A proposal can pass or fail it.
5. Write `brief.md` in the working folder. It has only facts, so that you do not lead the architects to one design. Do not name `criteria.md` in it, and do not write a shape that you prefer.

```markdown
# Brief: <name>

RULES <path of SKILL.md of this skill>
IN docs/system/<name>.md
IN <each decision record or file of the repository that matters>

## The request
<the exact words of the user>

## Today
<the parts, the hosting and the owner of each kind of data, with file:line. Or: no code exists>

## Load and Limits
<a copy of this part of the document>

## Decisions of the user
<each technology, service or answer that is closed, and each exception that the user accepted>
```

## 2. Start the architects

Start all of them in one message. The prompts differ only in the priority and the output:

```
BRIEF docs/system/.work/<name>/brief.md
PRIORITY <one row of the table>
OUT docs/system/.work/<name>/proposal-<a, b or c>.json
```

| Proposal | Priority |
|---|---|
| a | The fewest parts |
| b | The peak load, and the failure of each part |
| c, only with 3 | The least work to operate, and the lowest cost each month |

Use the name exactly as your list of agents shows it, for example `sdd:spec-architect`. If a name exists with and without the prefix, use the name without it. In Codex, set `agent_type` to the name. Wait until all of them end. Do not research or design in this time.

If an architect fails or writes no file, continue with the others and tell the user. If only one proposal is left, compare it with the simplest shape of "Step 2". If none is left, do "Step 2" and "Step 3" of `SKILL.md`.

## 3. Compare and merge

1. Read each proposal in full.
2. Check each one against the limits. Do the calculation of its largest costs again.
3. Give each proposal a result for each criterion of `criteria.md`, with the number or the fact that decides it.
4. Select the base: the proposal that passes the most important criteria. If two are equal, take the one with fewer parts.
5. Go through the other proposals. Take only what makes the base better on a criterion, usually one or two things from each. Change the base so that the result is one design: one owner for each kind of data, and no two parts for one job. Then calculate the total again.
6. If a merged part has no price in any proposal, research only that part.
7. If the proposals have the same shape, say so. The agreement is a good sign, and a merge is then optional.
8. If the proposals differ because they read one fact in two ways, ask the user for that fact. Correct Load and Limits as "Step 1" says. Start the architects again only if the user says yes.

An entry of `questions` that can change the selection is a question for the user now. Ask it before section 4.

## 4. The user selects

1. Show each shape in the chat, as "Step 2" of `SKILL.md` says: the merged design, each proposal, and one app with one database if no proposal has it. A shape that breaks a limit has one line with the limit. Give the total cost of each shape.
2. Show one table with the results: a row for each criterion, a column for each proposal and for the merged design. Below it, write what the merged design took from which proposal, and what you left out and why.
3. Recommend one shape, usually the merged design. Ask the user to select one.
4. Do steps 5 to 7 of "Step 3" for the selected shape. Take the options, the costs and the limits of the services from the proposals. Join the options of all proposals for the same part. Research only what no proposal has.

## 5. Complete the document

Continue with "Write the document" of `SKILL.md`. You write the document yourself: the proposals have the facts, and this chat has the answers of the user. After the question about the decision records, delete `docs/system/.work/<name>/`. If no other system design has a folder there, delete `docs/system/.work/` too.

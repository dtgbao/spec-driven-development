# A new spec

Goal: the request is recorded, with its workflow, before the first question about it.

## 1. Check the size

- **The request needs two or more specs, or its hosting, its load or its cost is open.** If `<folder of this file>/../../spec-system/SKILL.md` exists, ask the user which way to take:
  - A system design first (Recommended). Read that file and do it.
  - Only the first part as one spec.
  - The whole request as one spec. Offer it only if the request fits one spec. The interview then asks about the open hosting, load or cost.

  If that file does not exist and the request needs two or more specs, show how you would split it. The first spec has one thin main flow. Ask which one to start. Each spec then has one part.
- **A file in `docs/system/` lists this work under Specs.** Add `--system <path>` to the command below. The request is the row of the list and the words of the user. If the status of the file is not `Approved`, ask the user first.

## 2. Start it

1. Select the workflow. If the user did not name one, recommend one and ask.
   - `bugfix`: the behavior is wrong today. It proves the bug and finds the cause before the first document.
   - `design-first`: the user brings a technical design, or wants to select the design before the requirements.
   - `quick`: a well-understood change of any size. You ask about the requirements, then about the approach. One gate comes after all three documents.
   - `requirements-first`: all other features.
   - If the repository has no source code yet, say so in this question. The user corrects you if it is wrong. On a yes, add `--new-project` to the command below. A bugfix never has it.
2. Select a name of two to four lowercase words with hyphens.
3. Give the exact request on standard input:

```
TOOL new <name> --workflow <workflow> [--new-project] [--system <path>] --request - <<'REQUEST'
<exact words of the user>
REQUEST
```

   A `RECOMMEND` line names a companion skill that is not installed. Tell the user one time, and continue.
4. If the request asks for options, such as "any approaches for this feature?" or "check for alternative options and recommend one", read `options.md`.
5. If the request asks for another structure of a repository with code, run `TOOL restructure <name> "<exact words that ask for it>"`. Examples are "refactor this project", "change the folders" and "move to vertical slices". The question about the design approach then comes before the design. A clean-up inside one module is not such a request.

`new` prints the first phase. Read the file on its `READ` line, and continue in the same turn.

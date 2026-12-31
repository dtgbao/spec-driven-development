# Security scan

Goal: a report of each weakness in the code, with its proof and a recommended fix. The scan ends at the report. It changes no code.

A scan is not a spec. It has no `state.json` and no gate, and it does not use `spec.py`. `SCAN` is the command of `TOOL` with `scan.py` in place of `spec.py`.

## 1. Make sure that the user wants it

- Start only if the user asked for a security scan of the code in their own words. "Is this secure?", a bug or a review is not such a request. If you are not sure, ask.
- The skill `security` has the rules. If `<folder of this file>/../../security/SKILL.md` does not exist, tell the user to install it, and stop.

## 2. Make the map

Read the code before you ask. Do not look for weaknesses yet.

1. Find the scope: the codebase, or the feature or path that the user named. For a feature, also take the code that it reaches.
2. List the entries: routes, forms, messages, files, webhooks, tool calls, ports, jobs, commands. Write who can use each one.
3. Read `SECURITY.md` and the documents of the architecture, if they exist.
4. Divide the scope into areas. An area is a part of the system with its own risk, for example "login and sessions" or "file uploads". Two areas do not own the same files.
   - A feature has 1 to 3 areas. A codebase has 1 to 8. Use the smallest number that covers the scope.
   - In a codebase, one area has the secrets, the dependencies, the pipeline and the infrastructure files, if they exist.
   - If the code has more areas than the limit, take the ones with the most risk: input from strangers, login, rights, money and private data. Name the others in `left_out`.
5. Give each area only its topics, from the tables of the `security` skill.

## 3. Ask once

Show the areas in one table: the name, the files, the topics. Below it, name each area that you leave out. Then ask one question: "Start the security scan?" The question gives the scope and the number of `spec-scanner` subagents. Say that they run tests on the local code, change no code and cost credits. The options are `Start (Recommended)` and `Change the areas`.

An empty answer or a question is not a yes.

## 4. Scan

1. Write the plan. `<scope>` is a short name in lowercase words with hyphens. `test` is the command that runs one test, or an empty text.

```
SCAN new <scope> --plan - <<'PLAN'
{"scope": "<what you scan, for example The codebase>", "kind": "codebase", "test": "<command>",
 "areas": [{"name": "login", "files": ["src/auth"], "entries": ["POST /login src/auth/routes.py:12, anyone"], "topics": ["authentication-mfa", "session-management-and-cookies"]}],
 "left_out": ["<area>: <reason>"]}
PLAN
```

2. Start one `spec-scanner` for each `BRIEF` line, all in one message. The prompt of each is its `BRIEF` line, and nothing else.
3. When all return, run `SCAN report <name>`. It runs each proof again.

| It prints | Do |
|---|---|
| `MISSING` | Start a `spec-scanner` with that brief |
| `FORM` or `NOT PROVEN` | Give the lines of each area to its `spec-scanner`, or to a new one with the same `BRIEF` line. Then run `report` again |
| `NOT PROVEN` a second time | Run `report` with `--final`. The finding becomes `Informational` |
| `CHANGED` | Look at the file. If a proof left it, remove it by hand. If the user changed it, add `--allow <file>`. If you do not know, ask |
| `REPRODUCE` | Start `spec-e2e` with that line, and nothing else. Do one line at a time, because they use the same app. Then run `report` again |
| `DONE` | Go to section 5 |

## 5. Show the result

Your message has these parts:

1. The text after `SAY`, with its link unchanged.
2. The ID, the severity and the title of each finding, as the script prints them. Do not copy the proofs or the diffs.
3. One sentence that says what nobody checked. The end of the report has the list.
4. How to continue: `/sdd:spec new fix S1 of <path of the report>`. The proof of a finding is a test that fails now, so the fix can start from it. Name the most severe findings. With no finding, leave this part out.

Then stop. Do not fix a finding, do not start a spec and do not offer to do it in this turn. The recommended diffs are not tested.

Git ignores the report, because it tells how to attack open weaknesses. If the user wants to share it, name this risk first.

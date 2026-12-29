# Create the `verify-<app>` skill

This skill starts the real app, uses it as a user does, and keeps evidence. A developer does the same by hand before a pull request. It writes no test.

When a repository has this skill, the `spec` skill uses it in each spec: the design gets cases for the running app, and the last task drives the app with `spec-e2e`.

The reader of the skill is an agent that has never seen the app. Write each step for that reader.

`VERIFY_LINT` is `python3 <folder of this file>/scripts/verify_lint.py`. The forms are in `templates/verify-skill.md` and `templates/verify-feature.md`. Read both before you write.

If a task of a spec sent you here, its extract has the tool, the folder and the flows. Skip section 2, but check the tool with its `--version`, and ask before an install. Do not ask which app to start with. Section 6 is one line for the user.

Do the sections in order. If the skill exists already, do section 1 to find what changed, change only those parts, and then do sections 5 and 6.

## 1. Read the repository

Find each answer in the code, the README, the scripts and the config. Ask the user only what they do not show.

| Question | Look at |
|---|---|
| **Surface:** what does the user touch? | `python3 <folder of this file>/../spec-steering/scripts/steering.py detect` prints the project types. Web, mobile, desktop, CLI or TUI, API, library. If the script is not installed or prints no type, read the manifests |
| **Run:** which command starts it, on which port, with which variables? | README, package scripts, `Makefile`, compose files |
| **Data:** which migrations and seed data make it usable from an empty state? | Migration folder, seed scripts, fixtures |
| **Login:** which test account does it use? | Seed data, `.env.example`. Never use a real account or a production key |
| **Drive:** what drives it today? | Playwright or Cypress config, expect scripts, a debug port |
| **Isolation:** can a second instance run beside the one of the user? | Fixed ports, data folders, container names |

If the repository has more than one app, show the list and ask which one to start with. Make one skill for each app.

Then start the app, before you ask for the tool. Use a data folder and a port of its own, and stop it after the check. If it does not start, stop and report the command and the error. A skill for a broken app teaches wrong steps.

## 2. Select the tool

If the user named a tool, use it. Else show the options of the surface in a table, and recommend one. Give the reason from this repository, such as "the repository has `playwright.config.ts`". Ask, then stop.

| Surface | Recommend | Select another when |
|---|---|---|
| Web | [agent-browser](https://github.com/vercel-labs/agent-browser): a native CLI with small text snapshots, for many short actions. It also inspects the React tree | [playwright-cli](https://github.com/microsoft/playwright-cli): the repository uses Playwright already, a flow needs WebKit, or the team wants to turn a session into a `.spec.ts` file |
| iOS app | The simulator control of the harness, if your tools have one. It needs no install | [e2e](https://github.com/e2e-inc/e2e) with its MCP server (`npx e2e mcp`): the harness has none, the team uses more than one harness, or the app also runs on Android |
| Android app | [e2e](https://github.com/e2e-inc/e2e) with its MCP server | The harness can drive an emulator itself |
| Mobile web | `agent-browser` with the iOS Simulator | `playwright-cli --device`: an emulated screen is sufficient |
| Native desktop | [agent-desktop](https://github.com/vercel-labs/agent-desktop): it reads the accessibility tree on macOS, Windows and Linux | The app has a weak accessibility tree: use the screen control of the harness, if your tools have one |
| Electron | `agent-browser`, connected to the debug port | `agent-desktop`: the flow uses native menus or dialogs |
| CLI | The shell. It needs no install | |
| TUI | `tmux`, with `send-keys` and `capture-pane` | |
| API | `curl` | |
| Library | A small script that calls the public interface | |

- Both web tools can save a login state. So the login does not decide between them.
- A tool of the harness, such as a simulator control or a built-in browser, works only in that harness. Say this to the user. Write a fallback into the skill, or write that there is none.
- `e2e` sends usage data by default. `E2E_TELEMETRY_DISABLED=1` stops it. Its natural-language steps need a model login. Its exact locators need none.
- Check the tool with its `--version`. If it is absent, show the install command of its README and ask. Install only after a yes.
- Read the help of the installed version before you write its commands, for example `agent-browser skills get core` or `playwright-cli --help`. Do not write a command from memory.

## 3. Write the skill

The folder is `verify-<app>/`, with the short name of the app in lowercase:

| Harness | Folder |
|---|---|
| Claude Code | `.claude/skills/` |
| Copilot | `.github/skills/` |
| Codex, Devin, or a team with more than one of Codex, Copilot and Devin | `.agents/skills/` |

1. Write `SKILL.md` in the form of `templates/verify-skill.md`. Each command is one that you ran in this repository.
2. Write `features/README.md`, the feature map, and one file for each of the 3 to 5 most important features. Find them in the routes, the commands, the menus and the docs. Use the form of `templates/verify-feature.md`.
3. Each code block must run as it is written, after `Launch`. A block that mixes two pages teaches a wrong flow.
4. If a step needs a script, put it in the folder, make it executable, and show its call in `SKILL.md`.

Rules for the content:

- `Launch` goes from an empty state to a usable app, with migrations and seed data. "Usable" means that a user can do the first action. A process that answers is not sufficient.
- Use a port and a data folder of its own, if the app permits this. Else write that no second instance can run, and that the agent must stop if one runs.
- Name elements by role, label, `data-testid`, route or prompt text. Do not use coordinates or the tab order.
- Watch what a dry-run or a test mode really does. Do not trust its name.
- After an action, wait for something that the old screen does not have, such as the new URL. A text of the old screen makes the wait pass too early.
- Mock an outside service only where the app has an interface for it already.
- If the seed data cannot reach a flow, write this into `Gotchas`. Do not make the flow easier.
- Write each `rm` with its full path, for example `rm -r "${TMPDIR:-/tmp}/verify-shop"`. A harness can refuse `rm` with `$(…)`, a bare variable or a `*`, and the run then stops. Obey this in your own commands too.
- Write no password and no key into the skill. Name the variable or the seed file that holds it.

## 4. Lint

Run `VERIFY_LINT <folder of the skill>`. Correct each finding.

## 5. Prove it

A skill that never ran is a draft.

1. Make a new folder for the evidence outside the repository.
2. Start `spec-e2e` with one line as its prompt: `PROVE <path of SKILL.md> <feature> EVIDENCE <folder>`. It has a fresh context, so it also proves that the skill is complete and that the subagent has the tool. Use the name of the agent as your list of agents shows it.
3. Read its `report.json` and open the evidence. The report alone proves nothing.
4. Correct the skill, not the report. Then run step 2 again, until the feature passes.
5. After the cleanup, check three things: the evidence exists, no process of the run is left, and `git status` shows only the new skill.

If your list of agents does not have `spec-e2e` yet, do the run yourself. Then tell the user that the subagent is not proven, and that a new session must run `/spec-setup verify` once more.

If a sandbox of the harness blocks the browser, the simulator or a port, stop. Show the error to the user. Do not change the sandbox.

## 6. Report

Tell the user:

- The path of the skill, the tool and the features of the map.
- Which feature you proved, with the path of the evidence. Each other feature is not proven yet.
- Each step that the user must do before a run, for example start a simulator or log in.
- From now on, each new design of the `spec` skill has cases for the running app, and each plan ends with a run of the app. An open spec looks for the skill again before its review, and then adds the flows of this app to its plan. If a spec waits for this skill, give the command `/sdd:spec continue <name>`.
- Commit the folder and review it as code. Run `git check-ignore -v <path of SKILL.md>` first. If it prints a rule, Git ignores the skill, and the team does not get it. Show the rule and the command `git add -f <folder>`. Run `/spec-setup verify` again after a change of the start command or the tool. The last task of a spec adds its feature to the map.

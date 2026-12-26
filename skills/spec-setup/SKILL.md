---
name: spec-setup
description: Set the model and the reasoning effort of each subagent of the spec skill in Claude Code, Codex, Copilot or Devin. With verify, create the verify-<app> skill that drives the running app of this repository.
argument-hint: "[claude|codex|copilot|devin|verify]"
disable-model-invocation: true
---

# spec-setup

`SETUP` is `python3 <folder of this file>/scripts/spec_setup.py`. Run it from the repository of the user.

For `verify`, read `verify.md` in this folder and do its steps, for a new skill or for an update. Do none of the steps below. Do not ask if the user wants the skill: the command is the yes.

Claude Code needs no setup of the subagents. The plugin supplies them with default models. Use this skill there to change a model or an effort, and for `verify`.

1. Find the harness. It is the one that runs you, unless the user named another.
2. Run `SETUP models <harness>`. Show only the models that suit this work, not the full list.
3. Show one table: the five subagents, their work, and your recommended model and effort. Ask the user for the choice. Recommend a strong model with medium effort for `spec-analyst` and `spec-reviewer`. Recommend a medium model with medium effort for `spec-implementer`. Recommend a light model with high effort for `spec-explorer` and `spec-e2e`. `spec-e2e` decides if a result is correct, and a light model can report a false pass. Tell the user to select a medium model if that occurs. The user can select any model for each subagent. Tell them that the main agent writes the documents of a spec and finds the cause of a bug, so the model of their session decides the quality of the spec. Recommend a strong one.
4. Ask for the scope: `project` (this repository) or `user` (all repositories). Codex has only `user`.
5. Run the command with `--dry-run`, show the paths, and then run it:

`SETUP write <harness> --scope project --set spec-analyst=<model>:<effort> --set spec-explorer=<model>:<effort> …`

`--set all=<model>:<effort>` sets each subagent that has no other `--set`.

6. If the command prints `CONFLICT`, it wrote nothing. Setup did not write that file, or a person changed it. Show the difference to the user. Only after an explicit yes for that file, run the command again with `--overwrite <path>`. It keeps a `.bak` copy.
7. Tell the user to start a new session, because a harness reads its subagents at the start.
8. Look for `coding-standards/SKILL.md`, or the old `coding-standard/SKILL.md`, in `.claude/skills/`, `.agents/skills/` and `.github/skills/`. If it does not exist, recommend `/spec-steering`: it writes the standards of the repository, and the subagents of the `spec` skill then obey them. If it exists, tell the user that `/spec-steering update` refreshes it. Do not start it.
9. Look for `verify-*/SKILL.md` in the same three folders.
   - If there is none, ask the user: "Do you want a `verify-<app>` skill? An agent then starts your app and uses it as you do, and each spec ends with that check." Name the app and its surface in the question. Ask also which tool they want, if they have one in mind. On a yes, read `verify.md` in this folder and do its steps. On a no, tell the user that `/spec-setup verify` creates it later.
   - If it exists, tell the user that `/spec-setup verify` updates it.

10. Run `python3 <folder of this file>/../spec/scripts/checks.py`. Name each `MISSING` line in one short item: the language has no lint, format or type tool. Say that the next `/sdd:spec new` offers to add it. Do not add it here.

To remove the files: `SETUP remove <harness> --scope <scope>`. It deletes only files that setup wrote and that nobody changed.

An older version also wrote the subagents `spec-author` and `spec-diagnoser`. The plugin does not use them now. If such a file exists, tell the user that they can delete it.

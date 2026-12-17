---
name: spec-setup
description: Set the model and the reasoning effort of each spec-flow subagent in Claude Code, Codex, Copilot or Devin.
argument-hint: "[claude|codex|copilot|devin]"
disable-model-invocation: true
---

# spec-setup

`SETUP` is `python3 <folder of this file>/scripts/spec_setup.py`. Run it from the repository of the user.

Claude Code needs no setup. The plugin supplies the subagents with default models. Use this skill there only to change a model or an effort.

1. Find the harness. It is the one that runs you, unless the user named another.
2. Run `SETUP models <harness>`. Show only the models that suit this work, not the full list.
3. Show one table: the six subagents, their work, and your recommended model and effort. Ask the user for the choice. Recommend a strong model with high effort for `spec-author`, `spec-analyst` and `spec-reviewer`. Recommend a medium model with medium effort for `spec-explorer` and `spec-implementer`. Recommend a light model with medium effort for `spec-e2e`, such as Haiku. If the harness has no light model, recommend the model of `spec-implementer`. The user can select any model for each subagent.
4. Ask for the scope: `project` (this repository) or `user` (all repositories). Codex has only `user`.
5. Run the command with `--dry-run`, show the paths, and then run it:

`SETUP write <harness> --scope project --set spec-author=<model>:<effort> --set spec-explorer=<model>:<effort> …`

`--set all=<model>:<effort>` sets each subagent that has no other `--set`.

6. If the command prints `CONFLICT`, it wrote nothing. Setup did not write that file, or a person changed it. Show the difference to the user. Only after an explicit yes for that file, run the command again with `--overwrite <path>`. It keeps a `.bak` copy.
7. Tell the user to start a new session, because a harness reads its subagents at the start.
8. Look for `coding-standards/SKILL.md`, or the old `coding-standard/SKILL.md`, in `.claude/skills/`, `.agents/skills/` and `.github/skills/`. If it does not exist, recommend `/spec-steering`: it writes the standards of the repository, and the spec-flow subagents then obey them. If it exists, tell the user that `/spec-steering update` refreshes it. Do not start it.

To remove the files: `SETUP remove <harness> --scope <scope>`. It deletes only files that setup wrote and that nobody changed.

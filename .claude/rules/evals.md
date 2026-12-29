---
paths:
  - "evals/cases/**"
  - "evals/iteration-*/**"
  - "evals/fixtures/**"
  - "evals/grade.py"
  - "evals/system_checks.py"
  - "evals/STORIES.md"
---

# Check each eval against the goal of its skill

- An eval shows if a skill reaches its goal.
- An eval does not show if the agent followed each sentence of the skill.

## Find the goal first

- For `spec`, use the goal and the objectives of [spec-goal.md](spec-goal.md).
- For each other skill, use the `description` and the text before the first numbered section of its `SKILL.md`.
- Write the goal and 3 to 7 objectives in your message before you write the expectations.

## Write the expectations

- Connect each expectation to one objective. Remove an expectation that has no objective.
- Give each objective at least one expectation.
- Check the result for the user, not the path to it. Check an order or a wording only if an objective needs it.
- Accept each good solution. Two good designs can differ in each detail.
- Do not copy a detail of the skill or of its template into an expectation. The skill can keep the detail as guidance.
- Do not add an expectation for each fault of one run. Add it only if the fault breaks an objective.
- Write one condition in each expectation. Name the case, and say what is permitted and what is not sufficient.
- For a long list, name the important rows. One bad small row must not fail the check.
- Use a Python check for a form that a regex can decide. Use `judge()` only for meaning.

## When a judge check fails

- Examine the check before the skill.
- Read the evidence of each vote. Then read the transcript and the document of the run.
- Name the objective of the check. Decide if the result breaks it.
- If the result keeps the objective, loosen or remove the check. Do not change the skill.
- If the votes do not agree, write the check again with a clear case.
- If the simulated user or the fixture caused the fault, correct the eval. Do not change the skill.
- If the result breaks the objective, keep the check. Then correct the skill, and do the goal check of `spec-goal.md`.
- If you are not sure, show the user the evidence and your recommendation.
- Never loosen a check only to get a pass. Name the evidence that the run keeps the objective.
- Do the same for a Python check that fails.
- After a change of a check, grade the saved runs again. A judge call costs credits, so ask first.

## In your last message

- Give one line for each check that you loosened, removed or kept after a failure, with the reason.
- Say if the scores of older runs are not comparable.

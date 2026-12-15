# Analyze the requirements

1. Start `spec-analyst` with: `ANALYZE <name>`, the folder `.specs/<name>/`, and the output path `.specs/<name>/.flow/reports/analysis.json`.
2. If the report has `COUNTS: findings=0`, tell the user. Stop.
3. Read `.flow/reports/analysis.json`. Ask the user about one finding at a time. Give the two or three possible answers and your recommendation. Record each answer with `TOOL log`.
4. Put the answers in the artifact:
   - The gate is open: `TOOL reject <name> --note "Apply the answers in interview.md to: <criterion IDs>"`, then `TOOL next <name>`.
   - The artifact is already approved: start `spec-author` with the artifact path, the criterion IDs and `interview.md`. Then read `phases/sync.md`.

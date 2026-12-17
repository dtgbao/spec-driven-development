# Eval: /spec-steering new

Stage 1 of spec-steering, from a fixture repository to `coding-standards-draft/`. [cases.md](cases.md) has the cases and the metrics. `cases.json` has the planted facts.

Sign-offs: the user approved the 16 cases and the grading method on 2026-12-16, and two grader fixes after chunk 1 (the CONFLICT subject of a twin, and the lending version fact).

| File | Use |
|---|---|
| `run_eval.py` | runs each (case, rep) with `claude -p` and this plugin, then grades it |
| `grade_case.py` | the grader, programmatic only |
| `test_grade_case.py` | oracle, null and error checks of the grader. No model call |
| `_oracle/` | a hand-written skill that passes all facts of `fastapi-legacy` |
| `_state.json` | metrics, splits, harness paths and the approved harness sha |
| `baseline/`, `v<N>/` | `results.jsonl`, `errors.jsonl`, `traces/`, `out/` of each variant |

```bash
python3 -B -m unittest test_grade_case
```

```bash
python3 -B run_eval.py --variant baseline --reps 2 --concurrency 4
```

```bash
python3 -B run_eval.py --variant baseline --regrade
```

- The fixtures are in `evals/fixtures/steering/`. `make_repo.py TARGET steering/<id>` builds one.
- A change of the runner, the grader, `cases.json`, a fixture or `steering.py` changes the harness sha. The runner then stops until a person runs it once with `--approve-harness`.
- A run costs credits. Run it only on the user's yes.

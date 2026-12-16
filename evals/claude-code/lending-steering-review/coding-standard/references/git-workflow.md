# Git workflow

Commit messages. The tests that a commit carries are in `testing-standards.md` (`test-change-with-test`).

| ID | Impact | Rule |
|---|---|---|
| `git-body-says-why` | MEDIUM | Give the reason in the body: who asked, or which problem it fixes |
| `git-subject-imperative` | LOW | Write the subject of a commit as an instruction, in the imperative mood |

## `git-body-says-why`: Give the reason in the body: who asked, or which problem it fixes

**Impact:** MEDIUM. The diff shows what changed, and the body is the only place that holds why. The fee bug of the due date was found by reading the reason of 6ced34b against the code.
**Evidence:** user, 2026-12-16; 8ba4542, d0c3936, 6ced34b, 8664579

**Incorrect (the body repeats the diff, or is empty):**

```
Charge a minimum late fee of one day

Changed days_late to max(days_late, 1) in late_fee.
```

**Correct (the reason of the desk):**

```
Charge a minimum late fee of one day

The desk asked for it: a fee of 0.00 for a late book confused the staff.
```

## `git-subject-imperative`: Write the subject of a commit as an instruction, in the imperative mood

**Impact:** LOW. One form makes `git log --oneline` read as a list of changes.
**Evidence:** 8ba4542, d0c3936, 6ced34b, 8664579

**Incorrect (past tense, vague):**

```
Added late fee
fixes
```

**Correct (from the history):**

```
Charge a minimum late fee of one day
Limit a member to 3 active loans
```

## Open

- Branch names, pull request size, review and merge method: the repository has no `CONTRIBUTING.md`, no pull request template, and no commit lint.

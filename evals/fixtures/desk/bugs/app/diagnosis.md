# Diagnosis: second-renewal

**Symptom:** the second `desk renew 1` moves the due date again and shows no error.

## Attempts

- A test that calls `Library.renew(1)` two times: the second call raises `renewal limit reached: 1`, as it must.
- A test that renews a loan, returns another book, and renews again: the same error, as it must.

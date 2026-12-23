| ID | Flow | Expected | Symptom |
|---|---|---|---|
| R1 | Lend b-1 to m1 on 2026-03-02. Type `desk renew 1`, and then `desk renew 1` again. Look at `desk loans` | The second renewal shows `error: renewal limit reached: 1`, and the due date stays 2026-03-30 | The second renewal shows the loan with the due date 2026-04-13 |
